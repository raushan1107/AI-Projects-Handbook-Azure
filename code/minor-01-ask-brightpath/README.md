# 🎓 Ask BrightPath

A help-desk assistant that answers questions about BrightPath Institute's fees, refunds, scholarships, attendance, placements and campus rules, using **only** the institute's own documents, with numbered citations you can check. Built with **retrieval-augmented generation (RAG)** on **Azure AI Search** and a model on **Microsoft Foundry**.

![Screenshot of Ask BrightPath](docs/screenshot.png)

## The problem
BrightPath's front desk answers the same policy questions all day, and a general chatbot would make up refund rules with total confidence. Ask BrightPath finds the relevant paragraphs first, then answers from them only. If the documents don't say, it says so.

## Features
- Heading-aware **chunking** with overlap, and a source header on every chunk
- **Embeddings** (`text-embedding-3-small`) stored in an Azure AI Search **vector index** (HNSW)
- Three retrieval modes, **keyword**, **vector** and **hybrid** (merged with Reciprocal Rank Fusion), plus an optional **semantic ranker**
- **Grounded, cited answers** streamed live, with “I couldn't find this” when the documents don't answer
- **Citation check** in code: warns if the answer cites a source that wasn't retrieved
- **Follow-up rewriting**: “and for women?” becomes a full search query
- **Least privilege**: the admin key builds the index, and the app only has the query key
- **Retrieval evaluation** (`evaluate.py`): hit@1, hit@5 and MRR per mode on 16 labelled questions
- A side-by-side **retrieval comparison** view

## Architecture
```
INGEST (once):  data/docs/*.md -> chunking.py -> embeddings (Foundry) -> Azure AI Search index   [admin key]
ASK (each question):
  question -> rewrite_query (if follow-up) -> retrieve: keyword + vector (hybrid) -> top 5 chunks   [query key]
           -> stream_answer (gpt-4.1-mini, numbered sources) -> check_citations -> answer + sources
```

## Tech stack
Python 3.12 · Azure AI Search · azure-search-documents · Microsoft Foundry (gpt-4.1-mini, text-embedding-3-small) · openai SDK · Streamlit

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # Foundry + Search values
python chunking.py            # preview the chunks (no Azure calls)
python ingest.py              # build the index
python evaluate.py            # measure retrieval quality
streamlit run app.py
```

## Retrieval results
<!-- Paste your evaluate.py table here, e.g.
| mode | hit@1 | hit@5 | MRR |
|---|---|---|---|
| hybrid | ... | ... | ... |
-->

## What I learned
<!-- e.g. why hybrid beats keyword or vector alone on my data; why chunk headers matter; least privilege with search keys -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
