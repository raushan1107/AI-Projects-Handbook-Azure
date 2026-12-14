# 🎓 BrightPath Course Advisor

A streaming AI chat assistant that helps students choose the right course at a training institute, built with Python, Streamlit and a GPT model deployed on **Microsoft Foundry**.

![Screenshot of the Course Advisor](docs/screenshot.png)

## The problem
BrightPath Institute's admissions team answers the same "which course is right for me?" questions all day. This assistant gives instant, consistent first-level advice from the official course catalogue and hands anything it doesn't know over to the admissions team.

## Features
- Chat interface with answers that stream in word by word
- Recommendations grounded in the institute's real course catalogue (no invented fees or dates)
- System prompt kept in a version-controlled file, separate from the code
- Adjustable creativity (temperature) and a token counter for cost awareness
- Friendly error messages for wrong keys, wrong deployment names and rate limits
- Secrets in `.env`, never in source control

## Architecture
```
Browser ──> Streamlit app (app.py) ──> advisor.py ──HTTPS + api-key──> Microsoft Foundry
                                         │                              (gpt-4.1-mini deployment)
                     prompts/system_prompt.md + data/courses.json
```

## Tech stack
Python 3.12 · Streamlit · openai SDK (Responses API, Azure OpenAI v1 endpoint) · python-dotenv · Microsoft Foundry

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in your endpoint, key and deployment name
python check_connection.py  # should print "Connection OK"
streamlit run app.py
```

## What I learned
<!-- Write 3–5 bullets in your own words. Examples:
- How a deployment, endpoint and key fit together in Microsoft Foundry
- Why the system prompt is resent with every request, and how history length affects cost
- How temperature changes answers -->

## Next steps
<!-- Which "Take it further" idea will you add? -->

---
Built while following [Build, Ship, Get Hired: The AI Projects Handbook](https://github.com/raushan1107) by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
