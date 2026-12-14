"""
advisor.py - the "AI brain" of the Course Advisor.

This file knows how to talk to the model. It knows nothing about the web page.
Keeping AI logic separate from the UI (app.py) means you can test it on its own,
reuse it in another app, or swap Streamlit for FastAPI later without touching it.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    RateLimitError,
)

# ---------------------------------------------------------------------------
# 1. Settings: read from the .env file, never hard-coded
# ---------------------------------------------------------------------------
load_dotenv()  # copies the values in .env into environment variables

HERE = Path(__file__).parent
MAX_TURNS = 10  # how many past user+assistant exchanges we resend (controls cost)


def get_settings() -> dict:
    """Read the three values we need and fail early with a clear message."""
    env_names = {
        "endpoint": "AZURE_OPENAI_ENDPOINT",
        "api_key": "AZURE_OPENAI_API_KEY",
        "deployment": "AZURE_OPENAI_DEPLOYMENT",
    }
    settings = {key: os.getenv(env, "").strip() for key, env in env_names.items()}
    missing = [env_names[key] for key, value in settings.items() if not value]
    if missing:
        raise RuntimeError(
            f"Missing settings: {', '.join(missing)}. "
            "Copy .env.example to .env and fill in your values (see Setup S3)."
        )
    return settings


# ---------------------------------------------------------------------------
# 2. The client: one object that knows where the model is and how to sign in
# ---------------------------------------------------------------------------
def create_client(settings: dict) -> OpenAI:
    """Create an OpenAI client pointed at YOUR Azure endpoint.

    Azure OpenAI in Foundry exposes an OpenAI-compatible "v1" API, so we can use
    the standard openai library. We only change base_url (where to send requests)
    and api_key (how to prove who we are).
    """
    base_url = settings["endpoint"].rstrip("/") + "/openai/v1/"
    return OpenAI(base_url=base_url, api_key=settings["api_key"])


# ---------------------------------------------------------------------------
# 3. The system prompt: role + rules + the course catalogue
# ---------------------------------------------------------------------------
def build_instructions() -> str:
    """Combine the prompt template with the course catalogue.

    The catalogue is small (8 courses), so we simply place it inside the
    instructions. This is called "grounding by prompt". When the documents grow
    too large to fit, we switch to retrieval (RAG) - that is project N1.
    """
    template = (HERE / "prompts" / "system_prompt.md").read_text(encoding="utf-8")
    courses = json.loads((HERE / "data" / "courses.json").read_text(encoding="utf-8"))
    catalogue = "\n".join(
        f"- {c['name']} | {c['duration']} | {c['mode']} | fee INR {c['fee_inr']:,} | "
        f"prerequisites: {c['prerequisites']} | outcome: {c['outcome']} | next batch: {c['next_batch']}"
        for c in courses
    )
    return template.replace("{{COURSE_CATALOGUE}}", catalogue)


# ---------------------------------------------------------------------------
# 4. Ask the model and stream the answer back word by word
# ---------------------------------------------------------------------------
def stream_reply(client: OpenAI, deployment: str, instructions: str,
                 history: list[dict], temperature: float, usage: dict):
    """Yield the answer in small pieces as the model writes it.

    history  - the conversation so far: [{"role": "user"|"assistant", "content": "..."}]
    usage    - an empty dict; we fill in token counts when the answer finishes
    """
    recent = history[-(MAX_TURNS * 2):]  # keep the last N exchanges only

    stream = client.responses.create(
        model=deployment,            # the DEPLOYMENT name, not the model family
        instructions=instructions,   # the system prompt: role, rules, catalogue
        input=recent,                # the conversation the model should continue
        temperature=temperature,     # 0 = focused and repeatable, 1+ = more varied
        max_output_tokens=600,       # hard cap on answer length = cap on cost
        store=False,                 # we keep history ourselves; don't store it server-side
        stream=True,                 # send tokens as they are generated
    )

    for event in stream:
        if event.type == "response.output_text.delta":
            yield event.delta                      # a few characters of the answer
        elif event.type == "response.completed":
            u = event.response.usage
            usage.update(input=u.input_tokens, output=u.output_tokens, total=u.total_tokens)


# ---------------------------------------------------------------------------
# 5. Turn technical errors into messages a learner can act on
# ---------------------------------------------------------------------------
def friendly_error(exc: Exception) -> str:
    if isinstance(exc, AuthenticationError):
        return "🔑 The key was rejected (401). Check AZURE_OPENAI_API_KEY in .env, or regenerate it in the portal."
    if isinstance(exc, NotFoundError):
        return ("🔍 Not found (404). Check AZURE_OPENAI_DEPLOYMENT matches your deployment name exactly, "
                "and that the endpoint ends in .openai.azure.com/")
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds, or raise the tokens-per-minute limit on your deployment."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure. Check your internet connection and the AZURE_OPENAI_ENDPOINT value."
    if isinstance(exc, BadRequestError) and "content_filter" in str(exc):
        return "🛡️ That message was blocked by Azure's content filter. Please rephrase it."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The request was rejected (400): {exc.message}"
    return f"⚠️ Unexpected error: {exc}"
