# Notes for AI coding assistants

Project: ShopNest Product Copy Studio. It generates e-commerce listings as structured JSON with a model deployed in Microsoft Foundry.

- Python 3.11+. Libraries are pinned in `requirements.txt` (openai 2.x, pydantic 2.x, streamlit, python-dotenv).
- Client: `OpenAI(base_url=f"{endpoint}/openai/v1/", api_key=...)`. Do not use the `AzureOpenAI` class or `api_version`.
- Structured output: `client.responses.parse(..., text_format=ProductListing)` and `response.output_parsed`. Do not parse JSON by hand from free text.
- Don't add Pydantic `Field` constraints such as `max_length`, because not every strict-schema implementation accepts them. Length and count rules belong in `schema.check_listing()`.
- `schema.py` holds the schema and business rules; `copywriter.py` the model logic; `app.py` the UI only; `generate_all.py` the CLI batch.
- Prompts live in `prompts/` (brand voice and few-shot examples); product data in `data/products.csv`.
- Secrets come from `.env`. Never hard-code or print them. `output/` is generated and git-ignored.
