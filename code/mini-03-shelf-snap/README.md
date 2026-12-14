# 📸 ShopNest Shelf Snap

Turns a product photo into catalogue tags, accessible alt text and exact label text. It combines a **multimodal model** (structured outputs on Microsoft Foundry) with **Azure AI Vision OCR**, then compares what each one read.

![Screenshot of Shelf Snap](docs/screenshot.png)

## The problem
ShopNest has thousands of product photos with no search tags and no alt text, which hurts both search and accessibility. Staff also retype label text (sizes, materials) by hand. Shelf Snap does all three from one photo and flags weak photos for a reshoot.

## Features
- Sample photos, file upload, or a **live camera**
- Multimodal model → **structured JSON**: product type, category, colours, materials, visible text, search tags, alt text, photo issues
- **Azure AI Vision Read (OCR)** → every printed line with a confidence score, drawn as boxes on the photo
- **Model vs OCR comparison**: what the model missed, and what it may have misread
- `low` / `high` image detail switch, to see how image tokens affect cost

## Architecture
```
photo ─> prepare_image() ─┬─> responses.parse(input_image, text_format=ImageTags) ─> Foundry gpt-4.1-mini ─> tags + check_tags()
     (resize to 1024 px)  └─> ImageAnalysisClient.analyze(READ) ─────────────────> Azure AI Vision ────> lines + boxes
                                                     compare_text() <── both ──┘
```

## Tech stack
Python 3.12 · Streamlit · openai SDK (Responses API, image input, structured outputs) · azure-ai-vision-imageanalysis · Pillow · Pydantic · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # 4 values: see .env.example
python make_sample_images.py      # creates sample_images/
streamlit run app.py
```

## What I learned
<!-- e.g. how images are sent to a model (data URLs, detail levels, image tokens);
when to use OCR instead of a multimodal model; how one Foundry resource serves several AI services -->

## Next steps
<!-- Which "Take it further" idea will you add? -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
