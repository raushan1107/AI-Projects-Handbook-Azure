# 🛒 ShopNest Product Copy Studio

Turns raw product facts into consistent, on-brand e-commerce listings as **validated JSON** that a store database can import directly. Built with Python, Streamlit and structured outputs on **Microsoft Foundry**.

![Screenshot of Product Copy Studio](docs/screenshot.png)

## The problem
ShopNest's merchandising team writes every listing by hand: titles of different lengths, banned marketing claims, missing SEO fields. The website team then has to copy text from documents into the database. This tool generates every field in one call, in a fixed schema, and flags anything that breaks the brand rules for a human to check.

## Features
- **Prompt Lab**: compare the same product at three prompt levels (basic / role and rules / few-shot)
- **Structured outputs**: a Pydantic schema is sent to the model, so every reply has exactly the right fields and types, including a fixed category list
- **Business-rule checks** in code: lengths, bullet and keyword counts, banned claims, no prices
- **Batch export** of the whole catalogue to `listings.json`, from the UI or the command line (`generate_all.py`)

## Architecture
```
products.csv ─┐
brand_voice.md├─> copywriter.py ──responses.parse(text_format=ProductListing)──> Microsoft Foundry
examples.json ┘          │                                                       (gpt-4.1-mini)
                         └─> schema.check_listing() ──> app.py (Streamlit) / generate_all.py ──> listings.json
```

## Tech stack
Python 3.12 · Streamlit · openai SDK (Responses API, structured outputs) · Pydantic · python-dotenv · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in endpoint, key, deployment name
streamlit run app.py          # the UI
python generate_all.py        # or: batch export to output/listings.json
```

## What I learned
<!-- 3–5 bullets in your own words, e.g.
- Why few-shot examples beat long instructions for consistent formatting
- The difference between a schema (shape) and business rules (quality)
- How an enum in the schema stops the model inventing categories -->

## Next steps
<!-- Which "Take it further" idea will you add? -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
