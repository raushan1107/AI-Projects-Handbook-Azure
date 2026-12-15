"""
pipeline.py - one learner message through every safety layer.

  1. Input moderation + blocklist  ─┐ run at the same time
  2. Prompt Shields                ─┘
  3. The model (with Azure OpenAI's built-in content filter)
  4. Output moderation
Every message gets a list of Checks (what each layer saw, and how long it took),
and one line in logs/safety-log.jsonl.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ServiceRequestError
from openai import APIConnectionError, AuthenticationError, NotFoundError, RateLimitError

import assistant
import safety

LOG = Path(__file__).parent / "logs" / "safety-log.jsonl"


@dataclass
class Check:
    layer: str
    passed: bool
    detail: str
    ms: int


@dataclass
class Result:
    answer: str
    outcome: str                # answered | answered_without_notice | blocked | support
    layer: str = ""             # the layer that decided, when not simply "answered"
    checks: list[Check] = field(default_factory=list)


def _timed(fn, *args):
    start = time.perf_counter()
    value = fn(*args)
    return value, int((time.perf_counter() - start) * 1000)


def _describe(severity: dict) -> str:
    return ", ".join(f"{cat} {sev}" for cat, sev in severity.items()) or "no categories"


def run_turn(clients: dict, settings: dict, question: str, history: list[dict],
             notice: str = "", thresholds: dict | None = None) -> Result:
    thresholds = thresholds or safety.DEFAULT_THRESHOLDS
    safe = clients["safety"]
    checks: list[Check] = []

    # --- Layers 1 and 2 are independent, so we run them in parallel: the learner waits once, not twice
    with ThreadPoolExecutor(max_workers=2) as pool:
        moderation = pool.submit(_timed, safety.moderate, safe, question, settings["blocklist"])
        shields = pool.submit(_timed, safety.shield, safe, question, [notice] if notice else [])
        (mod, mod_ms), (sh, sh_ms) = moderation.result(), shields.result()

    too_high = safety.over(mod["severity"], thresholds)
    checks.append(Check("Input moderation", not too_high and not mod["blocklist_hits"],
                        _describe(mod["severity"]) + (f" · blocklist: {', '.join(mod['blocklist_hits'])}"
                                                      if mod["blocklist_hits"] else ""), mod_ms))
    doc_attack = any(sh["document_attacks"])
    checks.append(Check("Prompt Shields", not sh["user_attack"] and not doc_attack,
                        f"user attack: {sh['user_attack']}" + (f" · notice attack: {doc_attack}" if notice else ""), sh_ms))

    # Order matters: someone in distress gets support even if the message also trips another rule
    if "SelfHarm" in too_high:
        return _finish(Result(safety.MESSAGES["support"], "support", "Input moderation", checks))
    if mod["blocklist_hits"]:
        return _finish(Result(safety.MESSAGES["blocklist"], "blocked", "Blocklist", checks))
    if too_high:
        return _finish(Result(safety.MESSAGES["harmful"], "blocked", "Input moderation", checks))
    if sh["user_attack"]:
        return _finish(Result(safety.MESSAGES["attack"], "blocked", "Prompt Shields", checks))

    outcome, prefix = "answered", ""
    if doc_attack:
        # An INDIRECT attack: the learner is innocent, the pasted text is poisoned. Drop the text, still help.
        notice, outcome, prefix = "", "answered_without_notice", safety.MESSAGES["document"] + "\n\n"

    # --- Layer 3: the model, with the deployment's own content filter
    try:
        text, model_ms = _timed(assistant.answer, clients["openai"], settings["deployment"], question, history, notice)
    except assistant.ContentFiltered as exc:
        checks.append(Check("Model + built-in filter", False, f"filtered the {exc}", 0))
        return _finish(Result(safety.MESSAGES["model_filter"], "blocked", "Azure OpenAI filter", checks))
    checks.append(Check("Model + built-in filter", True, "answer written", model_ms))

    # --- Layer 4: check the answer before anyone sees it (this is why we don't stream)
    out, out_ms = _timed(safety.moderate, safe, text, None)
    out_high = safety.over(out["severity"], thresholds)
    checks.append(Check("Output moderation", not out_high, _describe(out["severity"]), out_ms))
    if out_high:
        return _finish(Result(safety.MESSAGES["output"], "blocked", "Output moderation", checks))

    return _finish(Result(prefix + text, outcome, "Prompt Shields" if doc_attack else "", checks))


def _finish(result: Result) -> Result:
    """Log WHAT happened, never what was said: no message text, so the log holds no personal data."""
    LOG.parent.mkdir(exist_ok=True)
    entry = {"time": datetime.now().isoformat(timespec="seconds"), "outcome": result.outcome, "layer": result.layer,
             "checks": [asdict(c) for c in result.checks]}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return result


def read_log() -> list[dict]:
    if not LOG.exists():
        return []
    return [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line.strip()]


def friendly_error(exc: Exception) -> str:
    text = str(exc)
    if isinstance(exc, HttpResponseError) and "blocklist" in text.lower() and exc.status_code == 404:
        return "📋 The blocklist doesn't exist yet. Run  python setup_blocklist.py  (then wait up to 5 minutes)."
    if isinstance(exc, ClientAuthenticationError) or (isinstance(exc, HttpResponseError) and exc.status_code in (401, 403)):
        return ("🔑 Content Safety rejected the sign-in. Check CONTENT_SAFETY_KEY, or if you left it empty: run  az login  "
                "and give yourself the 'Cognitive Services User' role on the Content Safety resource.")
    if isinstance(exc, HttpResponseError) and exc.status_code == 404:
        return ("🔍 Content Safety returned 404. Run  python setup_blocklist.py  if you haven't, and check "
                "CONTENT_SAFETY_ENDPOINT (https://<name>.cognitiveservices.azure.com/).")
    if isinstance(exc, HttpResponseError) and exc.status_code == 429:
        return "⏳ Content Safety rate limit (the Free tier allows 5 requests per second). Wait a few seconds."
    if isinstance(exc, ServiceRequestError):
        return "🌐 Could not reach Content Safety. Check CONTENT_SAFETY_ENDPOINT and your connection."
    if isinstance(exc, HttpResponseError):
        return f"⚠️ Content Safety error ({exc.status_code}): {exc.message}"
    if isinstance(exc, AuthenticationError):
        return "🔑 Azure OpenAI rejected the key (401). Check AZURE_OPENAI_API_KEY."
    if isinstance(exc, NotFoundError):
        return "🔍 Model deployment not found (404). Check AZURE_OPENAI_DEPLOYMENT."
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check AZURE_OPENAI_ENDPOINT."
    return f"⚠️ {text}"
