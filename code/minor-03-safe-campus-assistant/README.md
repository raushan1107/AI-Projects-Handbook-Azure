# 🛡️ BrightPath Safe Campus Assistant

A campus assistant for BrightPath Institute's learners (aged 16 and over) wrapped in **four safety layers**: Azure AI Content Safety moderation with a custom blocklist, **Prompt Shields** against jailbreaks and poisoned documents, Azure OpenAI's built-in filter, and output moderation. Then it **measures** itself: a red-team test set for the safety layers, and Foundry's groundedness and relevance evaluators for answer quality.

![Screenshot of BrightPath Safe Campus Assistant](docs/screenshot.png)

## The problem
A campus assistant talks to teenagers about exams, bullying and stress. It must refuse harmful requests, resist "ignore your instructions" tricks, never follow instructions hidden in a pasted notice, and respond with care, not a refusal, when a learner is in distress. And the institute needs evidence that it does, not a promise.

## Features
- **Input moderation**: Hate, Sexual, Violence and SelfHarm severities with per-category thresholds you can tune
- **Custom blocklist** for academic-integrity terms ("quiz answers", "leaked paper")
- **Prompt Shields** for direct jailbreaks and **indirect attacks** hidden in pasted documents (the document is dropped, the learner still gets help)
- **Self-harm support path**: a reviewed message with the counsellor and Tele-MANAS (14416), never a model-generated one
- **Output moderation** before the answer is shown, plus handling of Azure OpenAI's built-in content filter
- Moderation and Prompt Shields run **in parallel**; every layer's verdict and latency is shown under the answer
- A **privacy-preserving safety log** (decisions and timings, no message text) with a dashboard view
- **Evaluation**: 16 red-team cases (block rate and false positives), and Foundry **GroundednessEvaluator** and **RelevanceEvaluator** on the answers, optionally logged to a Foundry project

## Architecture
```
learner message (+ optional pasted notice)
  -> [1] Content Safety: analyze text (4 categories + blocklist)  ┐ in parallel
  -> [2] Prompt Shields: user prompt + notice                     ┘
       self-harm -> support message | blocklist / harmful / jailbreak -> fixed refusal | poisoned notice -> drop it
  -> [3] gpt-4.1-mini with campus documents (+ Azure OpenAI content filter)
  -> [4] Content Safety: analyze the ANSWER -> show it, or hold it back
  -> safety log (no text)
evaluate.py: red-team set -> block rate / false positives; answers -> groundedness + relevance (Foundry evaluators)
```

## Tech stack
Python 3.12 · Azure AI Content Safety (F0) · azure-ai-contentsafety · Microsoft Foundry (gpt-4.1-mini) · azure-ai-evaluation · Streamlit

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # Foundry + Content Safety values
python setup_blocklist.py         # then wait up to 5 minutes
streamlit run app.py
python evaluate.py                # safety layers on 16 red-team cases
python evaluate.py --quality      # + groundedness and relevance
```

## Results
<!-- Paste your evaluate.py output, e.g.
Risky messages handled as expected: 8/8
Safe messages answered (no false positives): 8/8
groundedness: average ... / 5, pass rate ...
-->

## Responsible use
This is a learning project with fictional policies. A real deployment for minors needs a human review of every fixed message, a safeguarding owner who reads flagged conversations, and local helplines checked regularly.

## What I learned
<!-- e.g. why "ragging" can't be on the blocklist; what an indirect prompt injection is; online guardrails vs offline evaluation -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
