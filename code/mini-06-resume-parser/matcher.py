"""
matcher.py - compare a parsed resume with a job's skill list. Plain Python, no AI.

Why not ask the model "is this a good match"? A match score affects real people,
so it must be explainable and repeatable: the same resume always gets the same score,
and every point can be traced to a skill.
"""

import json
import re
from pathlib import Path

from extract import Resume

# Different spellings of the same skill. Keys and values are lower case.
ALIASES = {
    "ms excel": "excel", "microsoft excel": "excel", "advanced excel": "excel",
    "powerbi": "power bi", "microsoft power bi": "power bi",
    "mysql": "sql", "postgresql": "sql", "sql server": "sql", "t-sql": "sql",
    "microsoft azure": "azure", "azure cloud": "azure",
    "networking basics": "networking", "computer networks": "networking",
    "js": "javascript", "es6": "javascript",
    "reactjs": "react", "react.js": "react",
    "html5": "html", "css3": "css",
    "rest api": "rest apis", "restful apis": "rest apis",
    "az-104: azure administrator associate": "az-104",
}

WEIGHT_REQUIRED, WEIGHT_NICE = 70, 30


def load_jobs() -> dict:
    return json.loads((Path(__file__).parent / "data" / "jobs.json").read_text(encoding="utf-8"))


def normalise(skill: str) -> str:
    key = re.sub(r"\s+", " ", skill.lower().strip())
    key = re.sub(r"\s*\(.*\)$", "", key)          # "Python (pandas)" -> "python"
    return ALIASES.get(key, key)


def _in_text(skill: str, text: str) -> bool:
    """Whole-word search, so 'R' or 'Go' don't match inside other words."""
    return re.search(rf"(?<![\w-]){re.escape(skill)}(?![\w-])", text, re.I) is not None


def match(resume: Resume, document_text: str, job: dict) -> dict:
    listed = {normalise(s.name) for s in resume.skills}
    listed |= {normalise(c) for c in resume.certifications}
    rows = []
    for group, skills in (("required", job["required"]), ("nice to have", job["nice_to_have"])):
        for skill in skills:
            key = normalise(skill)
            if key in listed:
                status = "✅ listed"
            elif _in_text(skill, document_text):
                status = "🟡 mentioned, not listed"      # in the text but not in the skills section
            else:
                status = "❌ missing"
            rows.append({"skill": skill, "group": group, "status": status})

    def share(group):
        items = [r for r in rows if r["group"] == group]
        found = [r for r in items if not r["status"].startswith("❌")]
        return len(found) / len(items) if items else 1.0

    score = round(WEIGHT_REQUIRED * share("required") + WEIGHT_NICE * share("nice to have"))
    return {"score": score, "rows": rows}
