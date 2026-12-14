# Notes for AI coding assistants

Project: BrightPath Course Advisor, a Streamlit chat app that calls a model deployed in Microsoft Foundry.

- Python 3.11+. Libraries are pinned in `requirements.txt` (openai 2.x, streamlit, python-dotenv).
- Use the `openai` library against the Azure OpenAI v1 endpoint: `OpenAI(base_url=f"{endpoint}/openai/v1/", api_key=...)`. Use the Responses API (`client.responses.create`), not the legacy `AzureOpenAI` client or Chat Completions.
- Secrets come from `.env` via python-dotenv. Never hard-code endpoints or keys. Never print keys.
- `advisor.py` holds the model logic; `app.py` holds the UI only. Keep it that way.
- The system prompt lives in `prompts/system_prompt.md`; course data in `data/courses.json`.
- Run: `streamlit run app.py`. Connection check: `python check_connection.py`.
