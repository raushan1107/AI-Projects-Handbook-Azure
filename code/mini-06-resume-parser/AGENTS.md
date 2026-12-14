# Notes for AI coding assistants

Project: Resume Parser, which reads a resume with Azure AI Document Intelligence and extracts structured data with a Microsoft Foundry model. It's a self-check tool for job seekers.

- Document Intelligence: `azure-ai-documentintelligence` 1.x.
  - Create it with `DocumentIntelligenceClient(endpoint=AZURE_AI_SERVICES_ENDPOINT, credential=AzureKeyCredential(key))`.
  - Call `begin_analyze_document("prebuilt-layout", io.BytesIO(data), pages="1-3", output_content_format=DocumentContentFormat.MARKDOWN).result()`.
  - Don't use the old `azure-ai-formrecognizer` package or `prebuilt-read` (no structure).
- Check the file before calling Azure: under 4 MB, and PDF/PNG/JPEG by magic bytes.
- Model: `responses.parse(text_format=Resume, temperature=0, store=False)`.
  - Schema fields have no defaults. Missing values are empty strings or lists.
- Never trust extracted values. `check_resume` verifies skills, email and phone against the document text.
- Date maths (`experience_months`) and job matching (`matcher.match`) are deterministic Python. Don't replace them with model calls.
- The match score is for the job seeker's own use. Don't add candidate ranking or rejection features.
- Never save uploaded files or extracted data to disk or logs. Cache only in memory (`st.cache_data`, with the client argument named `_client`).
- Streamlit: `width="stretch"`. Use `if`/`else` statements around `st.*` calls, never conditional expressions.
