# Notes for AI coding assistants

Project: Review Radar, a review-analytics dashboard built on Azure AI Language plus summaries from a Microsoft Foundry model.

- Language: `azure-ai-textanalytics` 5.x, using `TextAnalyticsClient(endpoint=AZURE_AI_SERVICES_ENDPOINT, credential=AzureKeyCredential(key))`.
  - Pipeline order is fixed: `detect_language` → `recognize_pii_entities` → `analyze_sentiment(show_opinion_mining=True)` → `extract_key_phrases`.
  - Steps after PII use `redacted_text` only. If redaction fails for a review, skip that review. Never fall back to the original text.
  - Send at most 5 documents per request (the PII limit). Check `doc.is_error` on every result; one bad document must not stop the batch.
  - Aspects come from `sentence.mined_opinions` → `opinion.target.text` / `.sentiment`, and `opinion.assessments[].text`.
- Model: `OpenAI(base_url=f"{endpoint}/openai/v1/", api_key=...)` with `responses.parse(text_format=...)` (`LabelBatch`, `ProductSummary`). Send redacted text only.
- Aggregations live in `insights.py` (pandas, no network). Keep the sentiment order and colours from `SENTIMENTS` / `SENTIMENT_COLOURS`.
- Streamlit: cache the pipeline with `st.cache_data` on the CSV bytes (name the client argument `_client` so it is not hashed). Use `width="stretch"`, and use `if`/`else` statements around `st.*` calls, never conditional expressions.
- Secrets come from `.env`. Never log or display original review text after analysis.
