"""
agent.py - talk to the Order Helper agent that setup_agent.py created in Foundry.

The agent lives in Foundry Agent Service (model + instructions + tools + file search).
Our code runs the FUNCTION tools, because only our code can touch ShopNest's database.

One conversation turn is a LOOP:
  send the message -> the agent asks for tools -> we run them -> send the results
  -> ... until the agent answers in text.
Write tools (create_return_request) STOP the loop and wait for the customer to confirm.
"""

import json
import os
from dataclasses import dataclass, field

from azure.ai.projects import AIProjectClient
from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ServiceRequestError
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from openai import (APIConnectionError, AuthenticationError, BadRequestError, NotFoundError,
                    PermissionDeniedError, RateLimitError)

import tools

load_dotenv()

MAX_ROUNDS = 6   # tool rounds per turn: stops a confused agent from looping forever
CANCELLED = json.dumps({"cancelled": True, "reason": "The customer chose not to go ahead."})


def get_settings(need_model: bool = False) -> dict:
    """No API keys: we sign in with Microsoft Entra ID (az login)."""
    settings = {
        "project_endpoint": os.getenv("FOUNDRY_PROJECT_ENDPOINT", "").strip(),
        "agent_name": os.getenv("AGENT_NAME", "shopnest-order-helper").strip(),
        "model": os.getenv("FOUNDRY_MODEL_NAME", "").strip(),
    }
    missing = ["FOUNDRY_PROJECT_ENDPOINT"] if not settings["project_endpoint"] else []
    if need_model and not settings["model"]:
        missing.append("FOUNDRY_MODEL_NAME")
    if missing:
        raise RuntimeError(f"Missing in .env: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
    return settings


def connect(settings: dict):
    """Return (project client, OpenAI-compatible client), both signed in as YOU."""
    # DefaultAzureCredential tries several sign-ins in order; on a laptop it finds your `az login`.
    project = AIProjectClient(endpoint=settings["project_endpoint"], credential=DefaultAzureCredential())
    return project, project.get_openai_client()


@dataclass
class Step:
    """One thing the agent did, for the 'what happened' trace in the app."""
    kind: str        # "tool", "search" or "approval"
    name: str
    detail: str
    result: str = ""


@dataclass
class Pending:
    """A write action the agent asked for, waiting for the customer's yes or no."""
    call_id: str
    name: str
    arguments: str

    @property
    def args(self) -> dict:
        try:
            return json.loads(self.arguments)
        except ValueError:
            return {}


@dataclass
class Turn:
    text: str
    steps: list[Step] = field(default_factory=list)
    pending: Pending | None = None


class OrderHelper:
    """One customer's conversation with the agent."""

    def __init__(self, client, agent_name: str, customer_id: str):
        self.client = client
        self.agent_name = agent_name
        self.customer_id = customer_id     # from the sign-in, NEVER from the model
        self.previous_id = None            # Foundry keeps the history; we keep a pointer to it
        self.tokens = 0
        self.pending: Pending | None = None
        self._held: list[dict] = []        # other tool results from the same round as the pending call

    def _send(self, items: list[dict]):
        options = {"previous_response_id": self.previous_id} if self.previous_id else {}
        response = self.client.responses.create(
            input=items,
            extra_body={"agent_reference": {"name": self.agent_name, "type": "agent_reference"}},
            **options,
        )
        self.previous_id = response.id
        if response.usage:
            self.tokens += response.usage.total_tokens
        return response

    def ask(self, text: str) -> Turn:
        if self.pending:
            raise RuntimeError("Confirm or cancel the pending return first.")
        start = self.previous_id
        try:
            return self._loop([{"role": "user", "content": text}], [])
        except Exception:
            # A half-finished turn would leave tool calls without answers: forget it, keep the history before it
            self.previous_id, self.pending, self._held = start, None, []
            raise

    def resolve(self, approved: bool) -> Turn:
        """The customer clicked Confirm or Cancel. Send the result and let the agent continue."""
        if self.pending is None:
            raise RuntimeError("Nothing is waiting for confirmation.")
        start, call, held = self.previous_id, self.pending, self._held
        self.pending, self._held = None, []
        if approved:
            output = tools.run_tool(call.name, call.arguments, self.customer_id)
        else:
            output = CANCELLED
        steps = [Step("approval", call.name, "confirmed" if approved else "cancelled", output)]
        items = held + [{"type": "function_call_output", "call_id": call.call_id, "output": output}]
        try:
            return self._loop(items, steps)
        except Exception:
            # Put the question back so the customer can click again.
            # Safe even if the return was created: create_return re-checks and refuses a duplicate.
            self.previous_id, self.pending, self._held = start, call, held
            raise

    def _loop(self, items: list[dict], steps: list[Step]) -> Turn:
        for _ in range(MAX_ROUNDS):
            response = self._send(items)
            calls = []
            for item in response.output:
                if item.type == "file_search_call":
                    steps.append(Step("search", "file_search", ", ".join(getattr(item, "queries", None) or [])))
                elif item.type == "function_call":
                    calls.append(item)
            if not calls:
                return Turn(response.output_text, steps)

            # Every function call in this round needs an output in the next request
            items, pending = [], None
            for call in calls:
                if call.name in tools.NEEDS_APPROVAL and pending is None:
                    pending = Pending(call.call_id, call.name, call.arguments)
                    continue
                if call.name in tools.NEEDS_APPROVAL:
                    output = json.dumps({"error": "Only one return can be confirmed at a time."})
                else:
                    output = tools.run_tool(call.name, call.arguments, self.customer_id)
                steps.append(Step("tool", call.name, call.arguments, output))
                items.append({"type": "function_call_output", "call_id": call.call_id, "output": output})

            if pending:
                # Pause: nothing is written until the customer says yes
                self.pending, self._held = pending, items
                return Turn(response.output_text, steps, pending)

        return Turn("Sorry, that took too many steps. Could you ask in a simpler way?", steps)


def friendly_error(exc: Exception) -> str:
    if isinstance(exc, ClientAuthenticationError):
        return ("🔑 Couldn't sign in to Azure. Run  az login  in this terminal "
                "(add --tenant <tenant-id> if you have several directories), then restart the app.")
    if isinstance(exc, PermissionDeniedError) or (isinstance(exc, HttpResponseError) and exc.status_code == 403):
        return ("🚫 You're signed in, but your account has no access to this Foundry project. "
                "Give yourself the 'Azure AI User' role on it (Part A, step 4), wait 5 minutes, try again.")
    if isinstance(exc, AuthenticationError) or (isinstance(exc, HttpResponseError) and exc.status_code == 401):
        return "🔑 Azure rejected the sign-in token (401). Run  az login --tenant <tenant-id>  for the right directory."
    if isinstance(exc, NotFoundError) or (isinstance(exc, HttpResponseError) and exc.status_code == 404):
        return ("🔍 Not found (404). Check FOUNDRY_PROJECT_ENDPOINT, and run  python setup_agent.py  "
                "so the agent named in AGENT_NAME exists.")
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, (APIConnectionError, ServiceRequestError)):
        return ("🌐 Could not reach Foundry. Check your connection and FOUNDRY_PROJECT_ENDPOINT "
                "(https://<resource>.services.ai.azure.com/api/projects/<project>).")
    if isinstance(exc, BadRequestError):
        return f"⚠️ The agent rejected the request (400): {exc.message}"
    if isinstance(exc, HttpResponseError):
        return f"⚠️ Foundry error ({exc.status_code}): {exc.message}"
    return f"⚠️ {exc}"
