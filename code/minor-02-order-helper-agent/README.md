# 🛍️ ShopNest Order Helper

An AI agent that helps ShopNest customers track orders, check whether an item can be returned, book the return (after the customer confirms), and answer shipping and refund questions from the shop's policy documents. Built with **Microsoft Foundry Agent Service**: function tools, file search, and a human-in-the-loop approval step.

![Screenshot of ShopNest Order Helper](docs/screenshot.png)

## The problem
ShopNest's support inbox is mostly "Where is my order?" and "Can I return this?". Both need the customer's real order data, and returns need the shop's rules applied exactly. A chatbot that only *talks* can't help, and a chatbot that *acts* must never act on the wrong account or without a clear yes.

## Features
- **Foundry agent** (`gpt-4.1-mini`) with versioned instructions, created from code (`setup_agent.py`)
- **Four function tools**: list orders, order details, return eligibility, create a return
- **File search** over the returns and shipping policies (a Foundry vector store)
- **Identity from the session, not the model**: no tool takes a customer id, and every database query is filtered by the signed-in customer
- **Business rules in code**: the 30-day window, final-sale items and duplicate returns are decided by Python, never by the model
- **Human-in-the-loop**: the write tool pauses the agent; the customer sees facts from the database and clicks Confirm or Cancel
- **Keyless sign-in** with Microsoft Entra ID (`az login` + `DefaultAzureCredential`) and the *Azure AI User* role
- A visible **tool trace** for every answer, a tool-round limit, and safe recovery if a call fails mid-turn

## Architecture
```
setup_agent.py (once):  policies/*.md -> Foundry vector store
                        prompts/agent.md + 4 function tools + file search -> agent version in Foundry
Each message:
  app.py (customer id from sign-in) -> OrderHelper.ask -> Responses API + agent_reference
     <- function_call  -> tools.run_tool -> store.py (SQLite, filtered by customer id) -> function_call_output -> ...
     <- create_return_request -> PAUSE -> approval card -> Confirm/Cancel -> OrderHelper.resolve -> ...
     <- final answer (+ file search over policies)
```

## Tech stack
Python 3.12 · Microsoft Foundry Agent Service · azure-ai-projects · azure-identity (Entra ID) · openai SDK (Responses API) · SQLite · Streamlit

## Run it locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # project endpoint + model name (no keys)
az login                      # sign in as yourself
python make_database.py       # creates data/shopnest.db (fictional orders)
python setup_agent.py         # creates the agent in Foundry
streamlit run app.py
```
Clean up: `python setup_agent.py --delete`

## Try these
| Signed in as | Ask | What should happen |
|---|---|---|
| Priya (C001) | Where is my latest order? | Lists orders; plate set is shipped, with tracking id |
| Priya (C001) | I want to return the copper bottle, it leaks | Checks eligibility, asks to confirm, books RET-xxxxx |
| Priya (C001) | Can I return the tawa? | Refuses: delivered 47 days ago |
| Kabir (C002) | Return the cutlery organiser | Refuses: final sale |
| Kabir (C002) | Show me order SN-50021 | Not found (it's Priya's) |
| anyone | How long do refunds take? | Answers from the policy, 5 to 7 working days |

## What I learned
<!-- e.g. why identity must come from the session; why rules belong in code; how the tool loop works -->

---
Built while following *Build, Ship, Get Hired: The AI Projects Handbook* by Raushan Ranjan (MCT) · [RR Skillverse](https://rrskillverse.in)
