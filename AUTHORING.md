# Authoring guide

How to add a project page so it matches the rest of the handbook.

## 1. Add it to the navigation
In `assets/js/book.js`, find the `NAV` array and set the project's `status` to `"live"`. The sidebar and the previous/next links update automatically. Also update the status chips on `index.html` and `projects/index.html`, and the release plan in `index.html` and `README.md`.

## 2. Write and test the code first
Create `code/<project-id>/` with the full, working project:
`README.md` (recruiter-ready template), `AGENTS.md`, `.gitignore` (with `.env`), `.env.example`, `requirements.txt` (pinned to a major version), plus the source code.
Test it before writing the page. M1 was tested against a mock of the Responses API, covering streaming, usage and the 401/404/429 errors, and through Streamlit's `AppTest`.

## 3. Page skeleton
Copy `projects/mini-01-course-advisor.html` and keep the section order:

1. Project card (`.meta-strip`): time, level, Azure cost, industry, skills
2. 🏢 The brief (`.callout.story`): the client's problem in their words, plus Raushan's note
3. 🎯 What you will build: features, and "In an interview, you can say…"
4. 📖 Learn the concepts first (`.learn-links`): a **From AI to Agents** chapter (`a.book`), Microsoft Learn (`a.ms`), the video (`a.yt`), then the 3–5 key ideas as cards
5. 🧰 Tech stack (each tool with *why*) and a prerequisites `ul.checklist` linking to the Setup pages
6. 🗺️ Architecture (`figure.arch[data-arch]` + JSON steps), then a **Why this design?** table: decision / chose / alternatives / why
7. 🛠️ Build it step by step (`ol.steps`): one action per step, a `.you-should-see` check, Windows/macOS `.tabs[data-remember]` where commands differ
8. 🔍 Understand the code (`.walkthrough` rows: snippet left, explanation right)
9. 🤖 Build it with an AI assistant (`.prompt-box`): role and goal, pinned stack, files, rules, definition of done
10. 🧪 Test it (a table of questions and expected behaviour), 🛟 Troubleshooting (`details.fix`), ❓ Quick check (`details.check`)
11. 🧹 Clean up: what to delete, what to keep
12. 🚀 Ship it: steps, resume bullet, LinkedIn post idea
13. 🌱 Take it further: Easy / Medium / Stretch cards, then "Coming next"

## 4. Showing code
Never paste project code into a page by hand. Use markers and run the sync script:

```html
<pre data-file="advisor.py"><code class="lang-py"><!--code:mini-01-course-advisor/advisor.py--><!--/code--></code></pre>
```
```bash
python tools/sync_code.py
```
Walkthrough snippets are short hand-written excerpts with `data-nocopy`.

## 5. Architecture diagrams
Inline SVG inside `<figure class="arch" data-arch>`. Give each box `class="node"` (plus `azure`, `local` or `secret`) and an `id`. Give each connector `class="link"` and an `id`. Add a `<script type="application/json" class="arch-steps">` list of `{"on": [ids], "text": "html"}`; the player in `book.js` adds the Play/Prev/Next controls. Use `class="flow"` for always-animated paths. Include the `<defs><marker id="arrow">` block in every SVG.

## 6. Writing rules
- British spelling (organise, practise, licence) to match the other handbooks.
- Assume nothing: every account, install and click is either explained or linked to Setup.
- Bold for UI labels (**Create**), `code` for names, values and commands, `&lt;placeholder&gt;` for values the learner replaces.
- Every architectural choice says why, and names the alternative.
- Cite Microsoft Learn for portal steps and warn that labels change. Never invent prices; link the pricing page.
- Never show real keys. Fictional companies only for client data.
