"""
settings.py - read .env once and create the clients every other file uses.

Content Safety supports both sign-in styles:
  - CONTENT_SAFETY_KEY set   -> key (simplest)
  - CONTENT_SAFETY_KEY empty -> Microsoft Entra ID (az login + "Cognitive Services User" role), like N2
"""

import os

from azure.ai.contentsafety import BlocklistClient, ContentSafetyClient
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

REQUIRED = {
    "openai_endpoint": "AZURE_OPENAI_ENDPOINT",
    "openai_key": "AZURE_OPENAI_API_KEY",
    "deployment": "AZURE_OPENAI_DEPLOYMENT",
    "safety_endpoint": "CONTENT_SAFETY_ENDPOINT",
}


def get_settings() -> dict:
    settings = {key: os.getenv(name, "").strip() for key, name in REQUIRED.items()}
    missing = [REQUIRED[key] for key, value in settings.items() if not value]
    if missing:
        raise RuntimeError(f"Missing in .env: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
    settings["safety_key"] = os.getenv("CONTENT_SAFETY_KEY", "").strip()           # optional
    settings["blocklist"] = os.getenv("CONTENT_SAFETY_BLOCKLIST", "brightpath-campus").strip()
    return settings


def openai_client(settings: dict) -> OpenAI:
    return OpenAI(base_url=settings["openai_endpoint"].rstrip("/") + "/openai/v1/", api_key=settings["openai_key"])


def _safety_credential(settings: dict):
    if settings["safety_key"]:
        return AzureKeyCredential(settings["safety_key"])
    return DefaultAzureCredential()


def safety_client(settings: dict) -> ContentSafetyClient:
    """Analyses text (harm categories + blocklists) and runs Prompt Shields."""
    return ContentSafetyClient(settings["safety_endpoint"].rstrip("/"), _safety_credential(settings))


def blocklist_client(settings: dict) -> BlocklistClient:
    """Creates and edits blocklists. Only setup_blocklist.py uses it."""
    return BlocklistClient(settings["safety_endpoint"].rstrip("/"), _safety_credential(settings))
