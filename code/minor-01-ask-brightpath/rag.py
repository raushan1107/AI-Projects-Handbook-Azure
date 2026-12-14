"""
rag.py - Retrieval-Augmented Generation in four small functions.

  rewrite_query()  follow-up question -> stand-alone search query
  retrieve()       query -> top chunks (keyword, vector or hybrid search)
  stream_answer()  question + chunks -> answer with [1] [2] citations
  check_citations() are the citations real?
"""

import re
from pathlib import Path

from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ResourceNotFoundError, ServiceRequestError
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery
from openai import APIConnectionError, AuthenticationError, BadRequestError, NotFoundError, OpenAI, RateLimitError

HERE = Path(__file__).parent
ANSWER_PROMPT = (HERE / "prompts" / "answer.md").read_text(encoding="utf-8")
REWRITE_PROMPT = (HERE / "prompts" / "rewrite.md").read_text(encoding="utf-8")
NOT_FOUND = "I couldn't find this in BrightPath's documents."   # the prompt asks for exactly this sentence
MODES = ["hybrid", "vector", "keyword"]
HISTORY_TURNS = 3       # past exchanges sent with each question (cost control)


def embed_query(oai: OpenAI, deployment: str, text: str) -> list[float]:
    """The question must be embedded with the SAME model as the chunks, or the numbers aren't comparable."""
    return oai.embeddings.create(model=deployment, input=[text]).data[0].embedding


def retrieve(search: SearchClient, oai: OpenAI, embedding_deployment: str, query: str,
             mode: str = "hybrid", top: int = 5, semantic: bool = False) -> list[dict]:
    """Find the chunks most likely to answer the query."""
    options = {"top": top, "select": ["id", "title", "section", "source", "content"]}
    if mode in ("vector", "hybrid"):
        vector = embed_query(oai, embedding_deployment, query)
        # In hybrid mode, fetch more vector candidates so the fusion step has plenty to choose from
        options["vector_queries"] = [VectorizedQuery(vector=vector, k_nearest_neighbors=top if mode == "vector" else 50,
                                                     fields="content_vector")]
    if semantic and mode != "vector":
        # The semantic ranker re-reads the top results with a language model and re-orders them
        options.update(query_type="semantic", semantic_configuration_name="default")
    results = search.search(search_text=None if mode == "vector" else query, **options)
    return [{
        "id": r["id"], "title": r["title"], "section": r["section"], "source": r["source"], "content": r["content"],
        "score": round(r["@search.score"], 4),
        "reranker": r.get("@search.reranker_score"),
    } for r in results]


def rewrite_query(oai: OpenAI, deployment: str, history: list[dict], question: str) -> str:
    """'And for hostel?' means nothing to a search engine. Turn it into a stand-alone question."""
    if not history:
        return question
    recent = "\n".join(f"{m['role']}: {m['content']}" for m in history[-HISTORY_TURNS * 2:])
    response = oai.responses.create(
        model=deployment, instructions=REWRITE_PROMPT,
        input=f"Conversation:\n{recent}\n\nFollow-up question: {question}",
        temperature=0, max_output_tokens=80, store=False,
    )
    return response.output_text.strip() or question


def sources_block(chunks: list[dict]) -> str:
    """Number the chunks so the model can cite them as [1], [2], ..."""
    return "\n\n".join(f"[{i}] (from {c['source']})\n{c['content']}" for i, c in enumerate(chunks, start=1))


def stream_answer(oai: OpenAI, deployment: str, question: str, chunks: list[dict],
                  history: list[dict], usage: dict):
    """Yield the answer as it is written. The sources go in the LAST message only, not in the history."""
    messages = history[-HISTORY_TURNS * 2:] + [{
        "role": "user",
        "content": f"<sources>\n{sources_block(chunks)}\n</sources>\n\nQuestion: {question}",
    }]
    stream = oai.responses.create(
        model=deployment, instructions=ANSWER_PROMPT, input=messages,
        temperature=0.2, max_output_tokens=700, store=False, stream=True,
    )
    for event in stream:
        if event.type == "response.output_text.delta":
            yield event.delta
        elif event.type == "response.completed":
            u = event.response.usage
            usage.update(input=u.input_tokens, output=u.output_tokens, total=u.total_tokens)


def check_citations(answer: str, source_count: int) -> tuple[list[int], list[int]]:
    """Return (citations that point at a real source, citations that don't)."""
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})
    return [n for n in cited if 1 <= n <= source_count], [n for n in cited if not 1 <= n <= source_count]


def friendly_error(exc: Exception) -> str:
    text = str(exc)
    if isinstance(exc, ClientAuthenticationError) or (isinstance(exc, HttpResponseError) and exc.status_code == 403):
        return "🔑 Azure AI Search rejected the key. The app needs AZURE_SEARCH_QUERY_KEY; ingest.py needs AZURE_SEARCH_ADMIN_KEY."
    if isinstance(exc, ResourceNotFoundError):
        return "🔍 Search index not found. Run  python ingest.py  first, and check AZURE_SEARCH_INDEX."
    if isinstance(exc, ServiceRequestError):
        return "🌐 Could not reach Azure AI Search. Check AZURE_SEARCH_ENDPOINT (https://<name>.search.windows.net)."
    if isinstance(exc, HttpResponseError) and "semantic" in text.lower():
        return "🧠 The semantic ranker isn't enabled on your search service. Enable it in the portal, or untick it."
    if isinstance(exc, HttpResponseError):
        return f"⚠️ Azure AI Search error ({exc.status_code}): {exc.message}"
    if isinstance(exc, AuthenticationError):
        return "🔑 Azure OpenAI rejected the key (401). Check AZURE_OPENAI_API_KEY."
    if isinstance(exc, NotFoundError):
        return ("🔍 Model deployment not found (404). Check AZURE_OPENAI_DEPLOYMENT and "
                "AZURE_OPENAI_EMBEDDING_DEPLOYMENT match your deployment names.")
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check your connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The model rejected the request (400): {exc.message}"
    return f"⚠️ {exc}"
