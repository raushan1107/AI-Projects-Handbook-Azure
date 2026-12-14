"""
llm.py - the two jobs we give the language model, plus friendly error messages.

  label_reviews()     -> an LLM sentiment label per review, to compare with the Language service
  summarise_product() -> an action-ready summary for one product
The model only ever receives REDACTED review text (see language.py).
"""

import time
from pathlib import Path
from typing import Literal

from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ResourceNotFoundError, ServiceRequestError
from openai import APIConnectionError, AuthenticationError, BadRequestError, NotFoundError, OpenAI, RateLimitError
from pydantic import BaseModel, Field

HERE = Path(__file__).parent
LABEL_PROMPT = (HERE / "prompts" / "label.md").read_text(encoding="utf-8")
SUMMARY_PROMPT = (HERE / "prompts" / "summary.md").read_text(encoding="utf-8")


class ReviewLabel(BaseModel):
    review_id: str
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    reason: str = Field(description="Why, in at most 12 words.")


class LabelBatch(BaseModel):
    labels: list[ReviewLabel]


class ProductSummary(BaseModel):
    one_line: str = Field(description="One sentence a busy manager can read in 5 seconds.")
    praise: list[str] = Field(description="2 to 3 things customers like, most common first.")
    complaints: list[str] = Field(description="2 to 3 problems customers report, most common first.")
    actions: list[str] = Field(description="2 to 3 concrete next steps for the ShopNest team, each starting with a verb.")
    verdict: Literal["healthy", "watch", "at risk"] = Field(
        description="healthy: mostly positive. watch: a repeated complaint. at risk: many negative reviews about one serious issue.")


def create_client(settings: dict) -> OpenAI:
    return OpenAI(base_url=settings["openai_endpoint"].rstrip("/") + "/openai/v1/", api_key=settings["api_key"])


def _review_lines(results: list[dict]) -> str:
    """One line per review. Only redacted text, never the original."""
    return "\n".join(f"[{r['review_id']}] ({r['rating']} stars) {r['redacted_text']}" for r in results)


def label_reviews(client: OpenAI, deployment: str, results: list[dict]) -> tuple[dict[str, str], int, float]:
    """Ask the model to label every review in ONE call. Returns ({id: label}, tokens, seconds)."""
    start = time.perf_counter()
    response = client.responses.parse(
        model=deployment,
        instructions=LABEL_PROMPT,
        input=_review_lines(results),
        text_format=LabelBatch,
        temperature=0,
        max_output_tokens=4000,
        store=False,
    )
    seconds = round(time.perf_counter() - start, 1)
    if response.output_parsed is None:
        raise ValueError("The model did not return labels (refusal or output too long).")
    wanted = {r["review_id"] for r in results}
    # Ignore any id the model made up; reviews it skipped simply have no label
    labels = {l.review_id: l.sentiment for l in response.output_parsed.labels if l.review_id in wanted}
    return labels, response.usage.total_tokens, seconds


def summarise_product(client: OpenAI, deployment: str, product: str, results: list[dict],
                      aspects: str, phrases: str) -> tuple[ProductSummary, int]:
    """Summarise one product from its redacted reviews plus the numbers the Language service found."""
    mine = [r for r in results if r["product"] == product and r["redacted_text"]]
    facts = (
        f"Product: {product}\n"
        f"Reviews ({len(mine)}):\n{_review_lines(mine)}\n\n"
        f"Aspects found by opinion mining (aspect, positive, negative):\n{aspects or 'none'}\n\n"
        f"Most common key phrases:\n{phrases or 'none'}"
    )
    response = client.responses.parse(
        model=deployment,
        instructions=SUMMARY_PROMPT,
        input=facts,
        text_format=ProductSummary,
        temperature=0.2,
        max_output_tokens=800,
        store=False,
    )
    if response.output_parsed is None:
        raise ValueError("The model did not return a summary.")
    return response.output_parsed, response.usage.total_tokens


def friendly_error(exc: Exception) -> str:
    """Turn errors from either service into one clear next step."""
    # Azure AI Language (azure-core exceptions)
    if isinstance(exc, ClientAuthenticationError):
        return "🔑 Azure AI Language rejected the key (401). Check AZURE_OPENAI_API_KEY (or AZURE_AI_LANGUAGE_KEY)."
    if isinstance(exc, ResourceNotFoundError):
        return "🔍 Language endpoint not found (404). AZURE_AI_SERVICES_ENDPOINT should look like https://<name>.cognitiveservices.azure.com/"
    if isinstance(exc, ServiceRequestError):
        return "🌐 Could not reach Azure AI Language. Check AZURE_AI_SERVICES_ENDPOINT and your connection."
    if isinstance(exc, HttpResponseError):
        if exc.status_code == 429:
            return "⏳ Azure AI Language is busy (429). Wait a minute and try again."
        return f"⚠️ Azure AI Language error ({exc.status_code}): {exc.message}"
    # Azure OpenAI (openai exceptions)
    if isinstance(exc, AuthenticationError):
        return "🔑 Key rejected (401). Check AZURE_OPENAI_API_KEY."
    if isinstance(exc, NotFoundError):
        return "🔍 Model not found (404). Check AZURE_OPENAI_DEPLOYMENT and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check your connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The model rejected the request (400): {exc.message}"
    return f"⚠️ {exc}"
