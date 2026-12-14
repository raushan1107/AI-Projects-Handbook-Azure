"""
language.py - every call to Azure AI Language lives here.

Pipeline for each batch of reviews (order matters):
  1. detect_language       -> which language is it? (needed by the next steps)
  2. recognize_pii_entities -> mask names, phones, emails, addresses FIRST
  3. analyze_sentiment      -> positive / neutral / negative / mixed + opinion mining
  4. extract_key_phrases    -> the topics people talk about
Steps 3 and 4 (and the LLM in llm.py) only ever see the REDACTED text.
"""

import csv
import io
import os
from pathlib import Path

from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()
HERE = Path(__file__).parent

BATCH_SIZE = 5          # PII recognition accepts at most 5 documents per request
MAX_REVIEWS = 100       # keeps one run cheap and predictable
MAX_CHARS = 5000        # the service limit is 5,120 characters per document
COLUMNS = ["review_id", "sku", "product", "rating", "text"]


def get_settings() -> dict:
    """Read the four values this project needs from .env and say exactly which are missing."""
    env_names = {
        "openai_endpoint": "AZURE_OPENAI_ENDPOINT",
        "services_endpoint": "AZURE_AI_SERVICES_ENDPOINT",
        "api_key": "AZURE_OPENAI_API_KEY",
        "deployment": "AZURE_OPENAI_DEPLOYMENT",
    }
    settings = {key: os.getenv(name, "").strip() for key, name in env_names.items()}
    missing = [env_names[key] for key, value in settings.items() if not value]
    if missing:
        raise RuntimeError(f"Missing in .env: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
    # Optional override, only if you created a separate Language resource
    settings["language_key"] = os.getenv("AZURE_AI_LANGUAGE_KEY", "").strip() or settings["api_key"]
    return settings


def create_language_client(settings: dict) -> TextAnalyticsClient:
    """One client for all four Language features. Same Foundry resource, same key as the model."""
    return TextAnalyticsClient(
        endpoint=settings["services_endpoint"],
        credential=AzureKeyCredential(settings["language_key"]),
    )


def load_reviews(csv_bytes: bytes | None = None) -> list[dict]:
    """Load the sample CSV (or an uploaded one) and check it has the columns we need."""
    raw = csv_bytes.decode("utf-8-sig") if csv_bytes else (HERE / "data" / "reviews.csv").read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows:
        raise ValueError("The CSV has no rows.")
    missing = [c for c in COLUMNS if c not in rows[0]]
    if missing:
        raise ValueError(f"The CSV is missing these columns: {', '.join(missing)}")
    if len(rows) > MAX_REVIEWS:
        raise ValueError(f"Please use at most {MAX_REVIEWS} reviews per run (this file has {len(rows)}).")
    reviews = []
    for row in rows:
        text = (row["text"] or "").strip()
        reviews.append({
            "review_id": row["review_id"].strip(),
            "sku": row["sku"].strip(),
            "product": row["product"].strip(),
            "rating": int(row["rating"]) if str(row["rating"]).strip().isdigit() else None,
            "text": text,
        })
    ids = [r["review_id"] for r in reviews]
    if "" in ids or len(set(ids)) != len(ids):
        raise ValueError("Every review needs its own, non-empty review_id.")
    return reviews


def _batches(items: list, size: int = BATCH_SIZE):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def _empty_result(review: dict) -> dict:
    """The shape of one analysed review. Note: the ORIGINAL text is deliberately not kept."""
    return {
        "review_id": review["review_id"], "sku": review["sku"], "product": review["product"],
        "rating": review["rating"], "language": None, "language_name": None, "language_confidence": None,
        "redacted_text": None, "pii": [], "sentiment": None, "scores": None,
        "aspects": [], "key_phrases": [], "error": None,
    }


def analyse_reviews(client: TextAnalyticsClient, reviews: list[dict], progress=None) -> list[dict]:
    """Run the 4-step pipeline in batches of 5. Returns one result dict per review, in the same order."""
    results = {r["review_id"]: _empty_result(r) for r in reviews}
    batches = list(_batches(reviews))

    for number, batch in enumerate(batches, start=1):
        if progress:
            progress(number, len(batches))

        # Documents that are empty or too long are reported, not sent
        docs = []
        for r in batch:
            if not r["text"]:
                results[r["review_id"]]["error"] = "Empty review text."
            elif len(r["text"]) > MAX_CHARS:
                results[r["review_id"]]["error"] = f"Review longer than {MAX_CHARS} characters."
            else:
                docs.append({"id": r["review_id"], "text": r["text"]})
        if not docs:
            continue

        # 1. Language detection. country_hint="IN" helps with short or mixed-language text.
        for doc in client.detect_language(docs, country_hint="IN"):
            res = results[doc.id]
            if doc.is_error:
                res["error"] = f"Language detection: {doc.error.message}"
                continue
            lang = doc.primary_language
            # "(Unknown)" happens for very short text; fall back to English
            res["language"] = lang.iso6391_name if lang.iso6391_name not in ("", "(Unknown)") else "en"
            res["language_name"] = lang.name
            res["language_confidence"] = round(lang.confidence_score, 2)

        # 2. PII redaction FIRST. Anything that fails here never reaches steps 3-4 or the LLM.
        pii_docs = [{"id": d["id"], "text": d["text"], "language": results[d["id"]]["language"]}
                    for d in docs if not results[d["id"]]["error"]]
        safe_docs = []
        if pii_docs:
            for doc in client.recognize_pii_entities(pii_docs):
                res = results[doc.id]
                if doc.is_error:
                    res["error"] = f"PII redaction failed, review skipped for privacy: {doc.error.message}"
                    continue
                res["redacted_text"] = doc.redacted_text
                res["pii"] = sorted({entity.category for entity in doc.entities})
                safe_docs.append({"id": doc.id, "text": doc.redacted_text, "language": res["language"]})
        if not safe_docs:
            continue

        # 3. Sentiment with opinion mining: which ASPECT of the product is liked or disliked
        for doc in client.analyze_sentiment(safe_docs, show_opinion_mining=True):
            res = results[doc.id]
            if doc.is_error:
                res["error"] = f"Sentiment: {doc.error.message}"
                continue
            res["sentiment"] = doc.sentiment
            scores = doc.confidence_scores
            res["scores"] = {"positive": round(scores.positive, 2), "neutral": round(scores.neutral, 2),
                             "negative": round(scores.negative, 2)}
            for sentence in doc.sentences:
                for opinion in sentence.mined_opinions:
                    res["aspects"].append({
                        "target": opinion.target.text.lower(),
                        "sentiment": opinion.target.sentiment,
                        "assessments": [a.text for a in opinion.assessments],
                    })

        # 4. Key phrases
        for doc in client.extract_key_phrases(safe_docs):
            if doc.is_error:
                results[doc.id]["error"] = f"Key phrases: {doc.error.message}"
                continue
            results[doc.id]["key_phrases"] = list(doc.key_phrases)

    return [results[r["review_id"]] for r in reviews]
