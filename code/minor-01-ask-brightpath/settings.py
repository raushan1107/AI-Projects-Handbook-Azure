"""
settings.py - read .env once and create the clients every other file uses.

Two Azure services, three keys, and the rule of LEAST PRIVILEGE:
  - the ADMIN key can create and delete indexes: only ingest.py uses it
  - the QUERY key can only search: the chat app uses it
"""

import os

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ENV_NAMES = {
    "openai_endpoint": "AZURE_OPENAI_ENDPOINT",
    "openai_key": "AZURE_OPENAI_API_KEY",
    "chat_deployment": "AZURE_OPENAI_DEPLOYMENT",
    "embedding_deployment": "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    "search_endpoint": "AZURE_SEARCH_ENDPOINT",
    "search_index": "AZURE_SEARCH_INDEX",
}


def get_settings(admin: bool = False) -> dict:
    """admin=True also requires the admin key (for ingest.py); the app only needs the query key."""
    names = dict(ENV_NAMES, search_key="AZURE_SEARCH_ADMIN_KEY" if admin else "AZURE_SEARCH_QUERY_KEY")
    settings = {key: os.getenv(name, "").strip() for key, name in names.items()}
    missing = [names[key] for key, value in settings.items() if not value]
    if missing:
        raise RuntimeError(f"Missing in .env: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
    return settings


def openai_client(settings: dict) -> OpenAI:
    return OpenAI(base_url=settings["openai_endpoint"].rstrip("/") + "/openai/v1/", api_key=settings["openai_key"])


def search_client(settings: dict) -> SearchClient:
    """Reads and writes DOCUMENTS in one index."""
    return SearchClient(settings["search_endpoint"], settings["search_index"], AzureKeyCredential(settings["search_key"]))


def index_client(settings: dict) -> SearchIndexClient:
    """Creates and deletes INDEXES. Needs the admin key."""
    return SearchIndexClient(settings["search_endpoint"], AzureKeyCredential(settings["search_key"]))
