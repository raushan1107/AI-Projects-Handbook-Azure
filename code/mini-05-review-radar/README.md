# 📡 Review Radar

Turn a pile of customer reviews into a dashboard a store team can act on. **Azure AI Language** detects the language, masks personal details, scores sentiment, finds which product *aspects* people like or dislike, and extracts key phrases. A model on **Microsoft Foundry** then writes an action-ready summary per product, and the app compares the purpose-built Language service against a general LLM on the same reviews.

![Screenshot of Review Radar](docs/screenshot.png)

## The problem
ShopNest, an online home and kitchen store, gets more reviews than anyone can read. Problems such as a weak bottle cap or poor glass packaging hide in the noise until returns pile up. Many reviews also contain phone numbers, emails and addresses that must not be copied into other tools.

## Features
- 4-step **Azure AI Language** pipeline in batches of 5: language detection → **PII redaction first** → sentiment with **opinion mining** → key phrases
- Privacy by design: later steps and the AI model only ever see redacted text. A review whose redaction fails is skipped, not sent.
- Dashboard: KPIs, sentiment by product (worst first), top key phrases, liked and disliked aspects
- Review explorer with PII badges and mined aspects
- Per-product summary (structured output): verdict, praise, complaints, next actions
- **Language service vs LLM**: agreement %, time and tokens on the same reviews
- Works with the 36-review sample or your own CSV (up to 100 reviews)

## Architecture
```
reviews.csv ─> load_reviews()
             ─> analyse_reviews() ─batches of 5─> Azure AI Language
                    detect_language ─> recognize_pii_entities ─> redacted text only
                    ─> analyze_sentiment(show_opinion_mining=True) ─> extract_key_phrases
             ─> insights.py (pandas) ─> dashboard
redacted reviews + aspects ─> summarise_product() / label_reviews() ─responses.parse─> Foundry gpt-4.1-mini
```

## Tech stack
Python 3.12 · Streamlit · azure-ai-textanalytics · openai SDK (structured outputs) · Pydantic · pandas · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # endpoint, key, deployment + AZURE_AI_SERVICES_ENDPOINT
streamlit run app.py
```

## Use your own reviews
A UTF-8 CSV with the columns `review_id, sku, product, rating, text`, at most 100 rows, with a unique `review_id` per row.

## Privacy
Personal details are masked by Azure AI Language before any other analysis. The original text is not kept in the results, and the AI model never receives it. The sample data is fictional.

## What I learned
<!-- e.g. why PII redaction must come first; when a purpose-built AI service beats an LLM (and when it does not); how opinion mining finds aspects -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
