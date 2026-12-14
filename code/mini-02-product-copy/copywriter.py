"""
copywriter.py - the AI logic for ShopNest's Product Copy Studio.

Two jobs:
  write_copy()       - free-text copy at three prompt "levels", for the Prompt Lab
  generate_listing() - a STRUCTURED listing that always matches schema.ProductListing
"""

import csv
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

from schema import ProductListing

load_dotenv()
HERE = Path(__file__).parent


# ---------------------------------------------------------------------------
# 1. Settings and client (same pattern as M1)
# ---------------------------------------------------------------------------
def get_settings() -> dict:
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


def create_client(settings: dict) -> OpenAI:
    base_url = settings["endpoint"].rstrip("/") + "/openai/v1/"
    return OpenAI(base_url=base_url, api_key=settings["api_key"])


# ---------------------------------------------------------------------------
# 2. Data and prompt files
# ---------------------------------------------------------------------------
def load_products() -> list[dict]:
    """Read the product facts the merchandising team exported as CSV."""
    with open(HERE / "data" / "products.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def product_facts(product: dict) -> str:
    """Turn one CSV row into a clear, labelled block of facts for the prompt."""
    features = "; ".join(x.strip() for x in product["features"].split(";"))
    return (
        f"Product name: {product['name']}\n"
        f"Material: {product['material']}\n"
        f"Size: {product['dimensions']}\n"
        f"Key features: {features}\n"
        f"Made for: {product['audience']}"
    )


BRAND_VOICE = (HERE / "prompts" / "brand_voice.md").read_text(encoding="utf-8")
EXAMPLES = json.loads((HERE / "prompts" / "examples.json").read_text(encoding="utf-8"))


def few_shot_messages() -> list[dict]:
    """Each example becomes a fake earlier exchange: the facts (user) and the
    ideal listing (assistant). The model copies the pattern - that is few-shot."""
    messages = []
    for ex in EXAMPLES:
        messages.append({"role": "user", "content": ex["facts"]})
        messages.append({"role": "assistant", "content": json.dumps(ex["listing"], ensure_ascii=False)})
    return messages


# ---------------------------------------------------------------------------
# 3. Prompt Lab: the same product at three prompt levels (free text)
# ---------------------------------------------------------------------------
LEVELS = {
    1: "Basic: one-line request",
    2: "Engineered: role + rules (instructions)",
    3: "Engineered + few-shot examples",
}


def write_copy(client: OpenAI, deployment: str, product: dict, level: int) -> tuple[str, int]:
    """Return (copy text, tokens used) for prompt level 1, 2 or 3."""
    if level == 1:
        request = {"input": f"Write a product description for {product['name']}."}
    elif level == 2:
        request = {"instructions": BRAND_VOICE, "input": product_facts(product)}
    else:
        request = {"instructions": BRAND_VOICE,
                   "input": few_shot_messages() + [{"role": "user", "content": product_facts(product)}]}

    response = client.responses.create(
        model=deployment, temperature=0.7, max_output_tokens=500, store=False, **request
    )
    return response.output_text, response.usage.total_tokens


# ---------------------------------------------------------------------------
# 4. Structured output: a listing that ALWAYS matches the schema
# ---------------------------------------------------------------------------
def generate_listing(client: OpenAI, deployment: str, product: dict) -> tuple[ProductListing, int]:
    """Return (validated ProductListing, tokens used)."""
    response = client.responses.parse(
        model=deployment,
        instructions=BRAND_VOICE,
        input=few_shot_messages() + [{"role": "user", "content": product_facts(product)}],
        text_format=ProductListing,  # the SDK turns the Pydantic class into a strict JSON schema
        temperature=0.7,
        max_output_tokens=800,
        store=False,
    )
    listing = response.output_parsed  # already a ProductListing object, not a string
    if listing is None:  # the model refused, or the answer was cut off
        raise ValueError("The model did not return a listing (refusal or answer too long).")
    return listing, response.usage.total_tokens


# ---------------------------------------------------------------------------
# 5. Friendly errors (same idea as M1)
# ---------------------------------------------------------------------------
def friendly_error(exc: Exception) -> str:
    if isinstance(exc, AuthenticationError):
        return "🔑 The key was rejected (401). Check AZURE_OPENAI_API_KEY in .env."
    if isinstance(exc, NotFoundError):
        return "🔍 Not found (404). Check AZURE_OPENAI_DEPLOYMENT and that the endpoint ends in .openai.azure.com/"
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds, or raise your deployment's tokens-per-minute limit."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure. Check your internet connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError) and "content_filter" in str(exc):
        return "🛡️ Blocked by Azure's content filter. Check the product text."
    if isinstance(exc, BadRequestError) and "response_format" in str(exc).lower():
        return "🧩 This model or API version doesn't support structured outputs. Use gpt-4.1-mini (Setup S3)."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The request was rejected (400): {exc.message}"
    return f"⚠️ {exc}"
