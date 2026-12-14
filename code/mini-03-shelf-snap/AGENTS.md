# Notes for AI coding assistants

Project: ShopNest Shelf Snap. A product photo goes to a multimodal model (structured tags) and to Azure AI Vision OCR (exact text), and the two results are compared.

- Python 3.11+. Libraries are pinned in `requirements.txt`.
- Model: `OpenAI(base_url=f"{AZURE_OPENAI_ENDPOINT}/openai/v1/", api_key=...)` with `client.responses.parse(..., text_format=ImageTags)`. Images are sent as `{"type": "input_image", "image_url": "data:image/jpeg;base64,...", "detail": "low"|"high"}`.
- OCR: `azure.ai.vision.imageanalysis.ImageAnalysisClient(endpoint=AZURE_AI_SERVICES_ENDPOINT, credential=AzureKeyCredential(key))` and `.analyze(image_data=bytes, visual_features=[VisualFeatures.READ])`. Do not use the retired Computer Vision v3.2 SDK.
- Always pass images through `prepare_image()` (EXIF fix, max 1024 px, JPEG) before either service.
- In Streamlit, don't call `st.*` inside a conditional expression such as `(st.a() if x else st.b())`, because Streamlit "magic" breaks. Use `if`/`else` statements. Use `width="stretch"`, not `use_container_width`.
- Secrets come from `.env`. Never hard-code or print them. The module split: `schema.py` (shape and rules), `vision.py` (services), `app.py` (UI).
