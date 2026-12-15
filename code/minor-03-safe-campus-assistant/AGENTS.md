# Notes for AI coding assistants

Project: BrightPath Safe Campus Assistant. A small campus Q&A model call, wrapped in Azure AI Content Safety layers, with offline evaluation.

- Content Safety SDK: `azure-ai-contentsafety` 1.x.
  - `ContentSafetyClient.analyze_text(AnalyzeTextOptions(text, categories, output_type=FOUR_SEVERITY_LEVELS, blocklist_names, halt_on_blocklist_hit=False))`.
  - Prompt Shields is NOT in the SDK. Call it with `client.send_request(HttpRequest("POST", "/text:shieldPrompt", params={"api-version": "2024-09-01"}, json={"userPrompt", "documents"}))`.
  - Auth: `AzureKeyCredential` when `CONTENT_SAFETY_KEY` is set, otherwise `DefaultAzureCredential` (role: Cognitive Services User).
  - Do NOT use the groundedness detection API. It's a preview, not on F0, region-limited, and retiring. Groundedness is measured with `azure-ai-evaluation` in `evaluate.py`.
- Pipeline order (`pipeline.run_turn`) is deliberate:
  1. Moderation and Prompt Shields run in parallel.
  2. Then self-harm (support), blocklist, harmful, then jailbreak.
  3. A poisoned notice is dropped and the question is still answered.
  4. Then the model, then output moderation.
  - No streaming: the answer must be checked before it's shown.
- Refusal and support messages are fixed text in `safety.MESSAGES`. Never generate them with the model.
- History holds ALLOWED turns only. The log stores outcomes, layers and timings, never message text.
- Don't add words that victims use ("ragging", "bullying") to the blocklist.
- `evaluate.py` imports `azure.ai.evaluation` lazily (it's slow to import). The judge is configured with `AzureOpenAIModelConfiguration` and a key.
- Streamlit: `width="stretch"`. Use `if`/`else` statements around `st.*` calls, never conditional expressions. Print only ASCII in CLI scripts (Windows consoles).
