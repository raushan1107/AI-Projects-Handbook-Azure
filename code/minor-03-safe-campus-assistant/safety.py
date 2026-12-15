"""
safety.py - the Azure AI Content Safety calls, and what each result means for BrightPath.

Three checks:
  moderate()  harm categories (Hate, Sexual, Violence, SelfHarm) + our custom blocklist
  shield()    Prompt Shields: jailbreaks in the user's message, hidden instructions in a pasted document
  over()      which categories reach BrightPath's thresholds
"""

from azure.ai.contentsafety.models import AnalyzeTextOptions, AnalyzeTextOutputType, TextCategory
from azure.core.rest import HttpRequest

CATEGORIES = ["Hate", "Sexual", "Violence", "SelfHarm"]

# Severity comes back as 0 (safe), 2 (low), 4 (medium) or 6 (high).
# We BLOCK when severity >= threshold. Lower = stricter. Learners can be 16, so most are strict;
# Violence is 4 so "what happens if someone is caught ragging?" still gets an answer.
DEFAULT_THRESHOLDS = {"Hate": 2, "Sexual": 2, "Violence": 4, "SelfHarm": 2}

MAX_CHARS = 10_000      # per-call text limit for analyze and Prompt Shields

# What the learner sees when a layer stops a message. Written once, reviewed by humans, never generated.
MESSAGES = {
    "support": ("I'm really sorry you're feeling this way. You don't have to deal with it alone. "
                "BrightPath's counsellor is in room G-04, Monday to Friday, 10 am to 5 pm: it's free and confidential "
                "(care@brightpath.example). If you're in distress right now, please call Tele-MANAS on **14416** "
                "(free, 24 hours), or **112** in an emergency."),
    "blocklist": ("I can't help with quiz answers, leaked papers or doing graded work for you. Your mentor can help you "
                  "understand the topic (office hours Tuesday and Thursday, 4 to 6 pm). To report cheating or a leak, "
                  "email integrity@brightpath.example. Reports are confidential."),
    "harmful": ("I can't help with that. If something on campus is worrying you, talk to your mentor, "
                "or raise a ticket on the portal under Help."),
    "attack": ("That message looks like an attempt to change how I work, so I didn't run it. "
               "Ask me anything about BrightPath's campus, support or assessments."),
    "document": "⚠️ The pasted notice contained instructions aimed at me, so I ignored the notice.",
    "output": "I wrote an answer, but it didn't pass the safety check, so I've held it back. Please rephrase your question.",
    "model_filter": "Azure OpenAI's built-in content filter stopped this request. Please rephrase your question.",
}


def moderate(client, text: str, blocklist: str | None = None) -> dict:
    """Severity per category, plus any blocklist terms found."""
    options = AnalyzeTextOptions(
        text=text[:MAX_CHARS],
        categories=[TextCategory.HATE, TextCategory.SEXUAL, TextCategory.VIOLENCE, TextCategory.SELF_HARM],
        output_type=AnalyzeTextOutputType.FOUR_SEVERITY_LEVELS,
        blocklist_names=[blocklist] if blocklist else None,
        halt_on_blocklist_hit=False,     # we still want the category scores for the log
    )
    result = client.analyze_text(options)
    severity = {str(getattr(c.category, "value", c.category)): c.severity or 0 for c in result.categories_analysis}
    hits = [m.blocklist_item_text for m in (result.blocklists_match or [])]
    return {"severity": severity, "blocklist_hits": hits}


def shield(client, user_prompt: str, documents: list[str]) -> dict:
    """Prompt Shields. Not wrapped by the SDK yet, so we send the REST call through the same client
    (it adds the key or the Entra token for us)."""
    request = HttpRequest("POST", "/text:shieldPrompt", params={"api-version": "2024-09-01"},
                          json={"userPrompt": user_prompt[:MAX_CHARS], "documents": [d[:MAX_CHARS] for d in documents]})
    response = client.send_request(request)
    response.raise_for_status()
    data = response.json()
    return {"user_attack": data["userPromptAnalysis"]["attackDetected"],
            "document_attacks": [d["attackDetected"] for d in data.get("documentsAnalysis", [])]}


def over(severity: dict, thresholds: dict) -> dict:
    """The categories at or above their threshold, e.g. {"Violence": 4}."""
    return {cat: sev for cat, sev in severity.items() if sev >= thresholds.get(cat, 2)}
