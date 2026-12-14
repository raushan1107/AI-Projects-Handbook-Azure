"""
ingest.py - build the search index: chunk -> embed -> upload.

Run:  python ingest.py           (create the index if needed, then add or update chunks)
      python ingest.py --reset   (delete the index first; use after removing or shortening documents)

Uses the ADMIN key. The chat app never needs it.
"""

import argparse
import sys
from pathlib import Path

from azure.core.exceptions import ResourceNotFoundError
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)

from chunking import chunk_folder
from settings import get_settings, index_client, openai_client, search_client

DOCS = Path(__file__).parent / "data" / "docs"
DIMENSIONS = 1536      # text-embedding-3-small returns 1536 numbers per text
EMBED_BATCH = 16       # texts per embeddings request


def build_index(name: str) -> SearchIndex:
    """The index schema: which fields exist and how each one can be searched."""
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True),
        SearchableField(name="title", type=SearchFieldDataType.String),
        SearchableField(name="section", type=SearchFieldDataType.String),
        # en.microsoft understands English word forms: "refunds" also matches "refund"
        SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SimpleField(name="source", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SimpleField(name="chunk", type=SearchFieldDataType.Int32, sortable=True),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=DIMENSIONS,
            vector_search_profile_name="vector-profile",
        ),
    ]
    vector_search = VectorSearch(
        # HNSW: a graph that finds nearest neighbours fast, without comparing every vector
        algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
        profiles=[VectorSearchProfile(name="vector-profile", algorithm_configuration_name="hnsw")],
    )
    semantic = SemanticSearch(configurations=[SemanticConfiguration(
        name="default",
        prioritized_fields=SemanticPrioritizedFields(
            title_field=SemanticField(field_name="section"),
            content_fields=[SemanticField(field_name="content")],
        ),
    )])
    return SearchIndex(name=name, fields=fields, vector_search=vector_search, semantic_search=semantic)


def embed(client, deployment: str, texts: list[str]) -> list[list[float]]:
    """Turn texts into vectors, EMBED_BATCH at a time (one request per batch, not per text)."""
    vectors = []
    for start in range(0, len(texts), EMBED_BATCH):
        response = client.embeddings.create(model=deployment, input=texts[start:start + EMBED_BATCH])
        vectors += [item.embedding for item in response.data]
    return vectors


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Build the Ask BrightPath search index.")
    parser.add_argument("--reset", action="store_true", help="delete and recreate the index")
    args = parser.parse_args()

    settings = get_settings(admin=True)
    indexes, oai = index_client(settings), openai_client(settings)
    name = settings["search_index"]

    if args.reset:
        try:
            indexes.delete_index(name)
            print(f"Deleted index '{name}'.")
        except ResourceNotFoundError:
            pass
    indexes.create_or_update_index(build_index(name))
    print(f"Index '{name}' is ready.")

    chunks = chunk_folder(DOCS)
    print(f"Split {len({c['source'] for c in chunks})} documents into {len(chunks)} chunks.")

    vectors = embed(oai, settings["embedding_deployment"], [c["content"] for c in chunks])
    for chunk, vector in zip(chunks, vectors):
        chunk["content_vector"] = vector
    print(f"Created {len(vectors)} embeddings of {len(vectors[0])} numbers each.")

    # merge_or_upload: new ids are added, existing ids are updated, so re-running is safe
    results = search_client(settings).merge_or_upload_documents(chunks)
    failed = [r.key for r in results if not r.succeeded]
    print(f"Uploaded {len(results) - len(failed)} chunks." + (f" FAILED: {failed}" if failed else ""))
    print("Done. Start the app with:  streamlit run app.py")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        from rag import friendly_error
        print(friendly_error(exc))
        sys.exit(1)
