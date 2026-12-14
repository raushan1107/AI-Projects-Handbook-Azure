# Notes for AI coding assistants

Project: Interview Voice Coach, built with Azure AI Speech (TTS and STT) and structured feedback from a Microsoft Foundry model.

- Speech: `azure-cognitiveservices-speech`, using `SpeechConfig(subscription=key, region=AZURE_SPEECH_REGION)`.
  - TTS: `SpeechSynthesizer(speech_config, audio_config=None)` returns bytes in `result.audio_data` (MP3 format).
  - STT: use **continuous** recognition from a WAV file (`start_continuous_recognition`, `recognized` / `canceled` / `session_stopped` events, a `threading.Event`). Don't use `recognize_once`, which stops at the first pause.
  - The SDK reports failures as `ResultReason.Canceled`. Turn these into exceptions.
  - Never use `AudioConfig(use_default_microphone=True)`. It records the server's microphone, not the user's. Audio comes from `st.audio_input(sample_rate=16000)`.
- Model: `OpenAI(base_url=f"{endpoint}/openai/v1/", api_key=...)` with `responses.parse(text_format=AnswerFeedback)`.
- Delivery stats (wpm, fillers) are computed in Python (`speaking_stats`), not by the model.
- In Streamlit, use `if`/`else` statements around `st.*` calls, never conditional expressions. Cache TTS with `st.cache_data`.
- Secrets come from `.env`. Never save user recordings.
