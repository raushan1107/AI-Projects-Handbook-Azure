"""
docintel.py - settings, clients, and reading a document with Azure AI Document Intelligence.

read_document(): PDF or image bytes -> Markdown text + quality numbers.
The "prebuilt-layout" model does OCR AND understands structure: headings,
paragraphs, columns, tables. Asking for Markdown keeps that structure for the LLM.
"""

import io
import os

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MAX_BYTES = 4 * 1024 * 1024    # 4 MB: the free tier's limit, and plenty for a resume
MAX_PAGES = "1-3"              # only read the first 3 pages: resumes are short, and pages cost money
LOW_CONFIDENCE = 0.8           # OCR words below this are worth a second look


def get_settings() -> dict:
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
    # Optional override, only if you created a separate Document Intelligence resource
    settings["docintel_key"] = os.getenv("AZURE_DOCINTEL_KEY", "").strip() or settings["api_key"]
    return settings


def create_clients(settings: dict) -> tuple[DocumentIntelligenceClient, OpenAI]:
    docintel = DocumentIntelligenceClient(
        endpoint=settings["services_endpoint"],
        credential=AzureKeyCredential(settings["docintel_key"]),
    )
    model = OpenAI(base_url=settings["openai_endpoint"].rstrip("/") + "/openai/v1/", api_key=settings["api_key"])
    return docintel, model


def check_file(data: bytes) -> None:
    """Reject files that would fail or cost money for nothing, before calling Azure."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"File is {len(data) / 1_048_576:.1f} MB. Please use a file under 4 MB.")
    signatures = (b"%PDF", b"\x89PNG", b"\xff\xd8\xff")      # PDF, PNG, JPEG
    if not data.startswith(signatures):
        raise ValueError("Please upload a PDF, PNG or JPG file.")


def read_document(client: DocumentIntelligenceClient, data: bytes) -> dict:
    """Run the layout model and return Markdown plus simple quality numbers."""
    check_file(data)
    # begin_... starts a long-running job on Azure; .result() polls until it is finished
    poller = client.begin_analyze_document(
        "prebuilt-layout",
        io.BytesIO(data),
        pages=MAX_PAGES,
        output_content_format=DocumentContentFormat.MARKDOWN,
    )
    result = poller.result()

    words = [w for page in (result.pages or []) for w in (page.words or [])]
    low = sorted({w.content.strip(",.;:|()") for w in words if w.confidence < LOW_CONFIDENCE} - {""})
    return {
        "markdown": result.content or "",
        "pages": len(result.pages or []),
        "words": len(words),
        "avg_confidence": round(sum(w.confidence for w in words) / len(words), 3) if words else 0.0,
        "low_confidence_words": low,
        "tables": len(result.tables or []),
    }
