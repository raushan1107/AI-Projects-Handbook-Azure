# 📄 Resume Parser

See your resume the way hiring software reads it. **Azure AI Document Intelligence** reads a PDF or photo of a resume, including two-column designs, and returns its text and structure as Markdown. A model on **Microsoft Foundry** turns that into structured JSON (skills, experience, education). Then plain Python checks every extracted skill against the document and scores the resume against a target job, explaining every point.

![Screenshot of Resume Parser](docs/screenshot.png)

## The problem
Job seekers at RR Skillverse Careers send the same resume everywhere without knowing how software reads it. Skills hidden in a fancy column, or mentioned in a project but missing from the skills list, can quietly cost them interviews. This tool shows them exactly what is extracted and what is missing for the job they want.

## Features
- Reads PDF, PNG or JPG (digital or scanned) with the **prebuilt-layout** model, output as Markdown
- OCR quality report: pages, words, average confidence, low-confidence words
- Structured extraction into a strict `Resume` schema (Pydantic + structured outputs, temperature 0)
- **Evidence checks** in code: flags any skill, email or phone not found word-for-word in the document, and impossible dates
- Experience in months, computed in code
- **Explainable job match**: listed / mentioned-but-not-listed / missing, per skill
- JSON download
- Three fictional sample resumes, including a two-column design (`make_sample_resumes.py`)

## Architecture
```
resume.pdf ─> check_file() ─> Document Intelligence prebuilt-layout (pages 1-3) ─> Markdown + word confidences
Markdown ─> extract_resume() ─responses.parse─> Foundry gpt-4.1-mini ─> Resume JSON
Resume + Markdown ─> check_resume() / experience_months() / match()  (plain Python) ─> Streamlit tabs
```

## Tech stack
Python 3.12 · Streamlit · azure-ai-documentintelligence · openai SDK (structured outputs) · Pydantic · pandas · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # endpoint, key, deployment + AZURE_AI_SERVICES_ENDPOINT
python make_sample_resumes.py
streamlit run app.py
```

## Responsible use
This is a **self-check for job seekers**, not a screening tool. The match score only compares skill keywords; it knows nothing about ability, and it must not be used to rank or reject candidates. Files are processed in memory, never saved by the app, and the model call uses `store=False`. The sample resumes are fictional.

## What I learned
<!-- e.g. why OCR + layout before the LLM; why every extracted fact needs evidence; why scoring is code, not AI -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
