# 🎤 Interview Voice Coach

Practise interview answers out loud and get instant, honest feedback. **Azure AI Speech** reads each question aloud and transcribes your spoken answer, the app measures your pace and filler words, and a model on **Microsoft Foundry** returns structured coaching: a score, a STAR check, strengths, improvements and a stronger version of *your* answer.

![Screenshot of Interview Voice Coach](docs/screenshot.png)

## The problem
Students preparing for their first tech job rarely get to practise out loud with feedback, because mentors can't run mock interviews for everyone. This coach is available any time, for any role, and judges content and delivery separately.

## Features
- Role-based question bank (data analyst, cloud support, career switcher)
- Neural **text to speech** with Indian English voices (cached, so each question is billed once)
- In-browser recording → **continuous speech to text** (`en-IN`), which keeps listening across pauses
- Delivery stats computed in code: words per minute, length, filler words
- Structured AI feedback (Pydantic + structured outputs): score, STAR, strengths, improvements, stronger answer, follow-up question
- A typing fallback for users without a microphone

## Architecture
```
questions.json ─> speak() ─TTS─> Azure AI Speech ─MP3─> browser 🔊
browser 🎙 (st.audio_input, 16 kHz WAV) ─> transcribe_wav() ─STT─> Azure AI Speech ─> transcript
transcript + speaking_stats() ─> get_feedback() ─responses.parse─> Foundry gpt-4.1-mini ─> AnswerFeedback
```

## Tech stack
Python 3.12 · Streamlit · azure-cognitiveservices-speech · openai SDK (structured outputs) · Pydantic · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # endpoint, key, deployment + AZURE_SPEECH_REGION
streamlit run app.py
```

## Privacy
Recordings are processed in memory and a temporary file that is deleted straight away. Nothing is saved by the app.

## What I learned
<!-- e.g. recognize-once vs continuous recognition; why audio format matters; why some feedback is better computed in code than asked of a model -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
