# Notes for AI coding assistants

Project: Ask BrightPath, a RAG help desk built on Azure AI Search (push model) and Microsoft Foundry models.

- Search SDK: `azure-search-documents`.
  - `SearchIndexClient` (admin key) is used ONLY in `ingest.py`. `SearchClient` with the QUERY key is used in `app.py` and `evaluate.py`. Keep it that way.
  - Index fields: `id` key, `title`, `section`, `content` (analyzer `en.microsoft`), `source`, `chunk`, and `content_vector` (`Collection(Edm.Single)`, 1536 dims, HNSW profile `vector-profile`). Semantic configuration is named `default`.
  - Hybrid retrieval: `search_text` plus `VectorizedQuery(vector=..., k_nearest_neighbors=50, fields="content_vector")`, with `top=k`. Vector mode: `search_text=None`.
- Embeddings: `client.embeddings.create(model=AZURE_OPENAI_EMBEDDING_DEPLOYMENT, input=[...])`, batched. The query must use the same model as the chunks.
- Chunk ids must use only letters, digits, `_`, `-` and `=`. Ingest uses `merge_or_upload_documents`, so it's idempotent; `--reset` recreates the index.
- Answers: Responses API streaming.
  - Numbered sources go in the LAST user message only. History is role and content only.
  - The prompt requires `[n]` citations and the exact NOT_FOUND sentence. Keep `check_citations` after every answer.
- Don't add outside knowledge to answers, and don't skip retrieval for "easy" questions.
- Secrets come from `.env`. Streamlit: `width="stretch"`. Use `if`/`else` statements around `st.*` calls, never conditional expressions.
