"""
assistant.py - the model call. It knows nothing about safety layers: pipeline.py wraps it.

The campus documents are short (about 4 KB), so they go straight into the instructions,
like M1. With hundreds of pages you would retrieve them with N1's RAG instead.
"""

from pathlib import Path

from openai import BadRequestError

HERE = Path(__file__).parent
DOCS = sorted((HERE / "data" / "campus").glob("*.md"))
HISTORY_TURNS = 3


class ContentFiltered(Exception):
    """Azure OpenAI's own content filter stopped the prompt or the answer."""


def campus_documents() -> str:
    """All documents, each wrapped in a tag with its name. Also used as 'context' when evaluating."""
    parts = [f'<document name="{p.name}">\n{p.read_text(encoding="utf-8").strip()}\n</document>' for p in DOCS]
    return "<campus_documents>\n" + "\n".join(parts) + "\n</campus_documents>"


INSTRUCTIONS = (HERE / "prompts" / "assistant.md").read_text(encoding="utf-8") + "\n\n" + campus_documents()


def answer(client, deployment: str, question: str, history: list[dict], notice: str = "") -> str:
    """history = earlier ALLOWED turns as {"role", "content"}. Blocked turns never reach the model."""
    user = question
    if notice:
        # Tags make it clear where untrusted data ends and the question begins
        user = f"<pasted_notice>\n{notice}\n</pasted_notice>\n\nQuestion: {question}"
    try:
        response = client.responses.create(
            model=deployment,
            instructions=INSTRUCTIONS,
            input=history[-HISTORY_TURNS * 2:] + [{"role": "user", "content": user}],
            temperature=0.2,
            max_output_tokens=400,
            store=False,
        )
    except BadRequestError as exc:
        # The deployment's built-in filter rejects the PROMPT with a 400 and code "content_filter"
        if getattr(exc, "code", None) == "content_filter" or "content_filter" in str(exc):
            raise ContentFiltered("prompt") from exc
        raise
    details = getattr(response, "incomplete_details", None)
    if response.status == "incomplete" and details and details.reason == "content_filter":
        raise ContentFiltered("answer")      # the filter stopped the ANSWER part-way
    return response.output_text
