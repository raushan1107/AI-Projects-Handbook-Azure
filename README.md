# Build, Ship, Get Hired: The AI Projects Handbook

*Twelve real-world generative AI and AI agent projects on Microsoft Foundry, from mini to major, built step by step and explained line by line.*

**Written by Raushan Ranjan (MCT)** · [LinkedIn](https://www.linkedin.com/in/raushanranjan) · [GitHub](https://github.com/raushan1107) · [RR Skillverse](https://rrskillverse.in) · Build-along videos: [Engineering Projects with Raushan](https://www.youtube.com/@engineeringprojectswithraushan) · Concept lessons: [@rrskillverse](https://www.youtube.com/@rrskillverse)

📖 **Read it online:** https://raushan1107.github.io/AI-Projects-Handbook-Azure/

This handbook is the hands-on companion to [From AI to Agents](https://raushan1107.github.io/From-AI-to-Agents-Handbook/). It builds on what the AI-901 and AI-103 courses teach. It is an independent learning resource and is not affiliated with or endorsed by Microsoft.

## Who it's for
College students, career switchers and AI-901 / AI-103 learners who want projects they understand and can show on GitHub and a resume. No professional experience is assumed.

## How the handbook is organised

| Part | What you do |
|---|---|
| **Start here** | How pages work, the RR Project Studio story, building responsibly with AI coding assistants |
| **Setup** | Azure and GitHub accounts, VS Code / Python / Git, your first Foundry project, budget alerts, publishing to GitHub |
| **Mini projects (M1–M6)** | One concept each: chat, structured output, vision, speech, language, document extraction |
| **Minor projects (N1–N4)** | RAG, tool-using agents, responsible AI guardrails, MCP and tracing |
| **Major projects (P1–P2)** | A multi-agent support desk and an admissions document-processing platform, deployed |

Every project solves a problem for one of three clients: **BrightPath Institute** (education), **ShopNest** (e-commerce) and **RR Skillverse Careers** (careers).

## Release plan

| Release | Contents | Status |
|---|---|---|
| 1 | Start here, Setup S0–S5, M1 Course Advisor Chat | ✅ Released |
| 2 | M2–M6 | ✅ Done: M2–M6 live |
| 3 | N1–N4 | In progress: N1 ✅ N2 ✅ N3 ✅ |
| 4 | P1–P2 | Planned |

## Run locally
The handbook is plain HTML, CSS and JavaScript, with no build step. Either double-click `index.html`, or serve the folder:

```bash
python -m http.server 8000
# open http://localhost:8000
```

## Maintaining
The full, tested code for each project lives in `code/<project>/`. Pages show that code through markers, so the page and the code can't drift apart. After changing any file in `code/`, run:

```bash
python tools/sync_code.py
```

See [AUTHORING.md](AUTHORING.md) for the page template and conventions.

## Publish with GitHub Pages
1. Push this folder to a GitHub repository (this one is `AI-Projects-Handbook-Azure`).
2. Repository **Settings → Pages → Build and deployment → Source: Deploy from a branch**, branch `main`, folder `/ (root)`.
3. The site appears at `https://<username>.github.io/<repository>/` within a few minutes. `.nojekyll` makes GitHub serve the files as they are.

## Folder map
```
index.html                 home: what this handbook is, project map, release plan
start/                     how-to-use, story, ai-assistants
setup/                     index (checklist), accounts, tools, foundry, costs, github-publish
projects/                  index + one page per project
code/<project>/            complete, tested code for each project (what learners push to GitHub)
assets/css/book.css        design system (palette shared with From AI to Agents)
assets/js/book.js          navigation, theme, copy buttons, tabs, checklists, architecture player
tools/sync_code.py         injects code/ files into pages
```

## Licence and citation
© Raushan Ranjan. All companies, people and data in the projects (BrightPath Institute, ShopNest and their catalogues) are fictional.
Cite as: Ranjan, R. (2026). *Build, Ship, Get Hired: The AI Projects Handbook*. RR Skillverse.
