"""
extract.py - turn the resume's Markdown into a structured Resume, then CHECK it.

  extract_resume()     Markdown -> Resume (structured outputs)
  check_resume()       compares the result with the document text: is every skill really there?
  experience_months()  date maths in code, not by the model
"""

import re
from datetime import date
from pathlib import Path
from typing import Literal

from azure.core.exceptions import ClientAuthenticationError, HttpResponseError, ResourceNotFoundError, ServiceRequestError
from openai import APIConnectionError, AuthenticationError, BadRequestError, NotFoundError, OpenAI, RateLimitError
from pydantic import BaseModel, Field

EXTRACT_PROMPT = (Path(__file__).parent / "prompts" / "extract.md").read_text(encoding="utf-8")


class Skill(BaseModel):
    name: str = Field(description="The skill exactly as written in the resume, e.g. 'Power BI'.")
    category: Literal["programming", "data", "cloud", "web", "tools", "soft skill", "domain", "other"]


class Job(BaseModel):
    title: str
    organisation: str
    kind: Literal["full-time", "part-time", "internship", "freelance", "other"]
    start: str = Field(description="YYYY-MM, or YYYY if the month is not given, or empty string.")
    end: str = Field(description="YYYY-MM, YYYY, 'present', or empty string.")
    highlights: list[str] = Field(description="Achievements as written in the resume, lightly shortened.")


class Education(BaseModel):
    qualification: str
    institution: str
    year: str = Field(description="Year or range as written, e.g. '2022 - 2025'. Empty string if missing.")
    score: str = Field(description="Percentage, CGPA or grade as written. Empty string if missing.")


class Resume(BaseModel):
    name: str
    email: str = Field(description="Empty string if missing.")
    phone: str = Field(description="Empty string if missing.")
    location: str = Field(description="Empty string if missing.")
    links: list[str] = Field(description="LinkedIn, GitHub, portfolio URLs as written.")
    headline: str = Field(description="One line describing the person, using the resume's own words.")
    skills: list[Skill] = Field(description="Every skill listed anywhere in the resume, no duplicates.")
    experience: list[Job] = Field(description="Jobs and internships, newest first. Not personal projects.")
    projects: list[str] = Field(description="Project names with their tech in brackets, as written.")
    education: list[Education]
    certifications: list[str]
    languages: list[str] = Field(description="Spoken languages, if listed.")


def extract_resume(client: OpenAI, deployment: str, markdown: str) -> tuple[Resume, int]:
    response = client.responses.parse(
        model=deployment,
        instructions=EXTRACT_PROMPT,
        input=f"<resume>\n{markdown}\n</resume>",
        text_format=Resume,
        temperature=0,           # extraction, not creativity: same input -> same output
        max_output_tokens=2500,
        store=False,             # do not keep this personal document on the service side
    )
    if response.output_parsed is None:
        raise ValueError("The model did not return a resume (refusal or output too long).")
    return response.output_parsed, response.usage.total_tokens


# ---------------------------------------------------------------------------
# Checks: never trust extracted data blindly
# ---------------------------------------------------------------------------
def _squash(text: str) -> str:
    """Lower-case and collapse spaces/punctuation so 'Power  BI' matches 'power bi'."""
    return re.sub(r"[^a-z0-9+#.@]+", " ", text.lower()).strip()


def check_resume(resume: Resume, document_text: str) -> list[str]:
    """Return human-readable warnings. Each one points at something to verify by eye."""
    text = _squash(document_text)
    digits = re.sub(r"\D", "", document_text)
    issues = []
    for skill in resume.skills:
        if _squash(skill.name) not in text:
            issues.append(f"Skill '{skill.name}' was not found word-for-word in the document. Possibly invented.")
    if resume.email and (not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", resume.email, re.I) or _squash(resume.email) not in text):
        issues.append(f"Email '{resume.email}' looks wrong or is not in the document.")
    phone_digits = re.sub(r"\D", "", resume.phone)
    if resume.phone and phone_digits not in digits:
        issues.append(f"Phone '{resume.phone}' is not in the document.")
    for job in resume.experience:
        start, end = _to_month(job.start), _to_month(job.end)
        if start and end and end < start:
            issues.append(f"'{job.title}' ends before it starts ({job.start} to {job.end}).")
    return issues


def _to_month(value: str, today: date | None = None) -> tuple[int, int] | None:
    """'2024-05' -> (2024, 5); '2024' -> (2024, 1); 'present' -> today; anything else -> None."""
    value = value.strip().lower()
    if value in ("present", "current", "now"):
        today = today or date.today()
        return today.year, today.month
    match = re.fullmatch(r"(\d{4})(?:-(\d{1,2}))?", value)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2) or 1)


def experience_months(resume: Resume, today: date | None = None) -> dict[str, int]:
    """Months of experience per kind of job, inclusive of start and end month."""
    totals: dict[str, int] = {}
    for job in resume.experience:
        start, end = _to_month(job.start, today), _to_month(job.end, today)
        if not (start and end) or end < start:
            continue
        months = (end[0] - start[0]) * 12 + (end[1] - start[1]) + 1
        totals[job.kind] = totals.get(job.kind, 0) + months
    return totals


def friendly_error(exc: Exception) -> str:
    """One clear next step for errors from either SDK."""
    if isinstance(exc, ClientAuthenticationError):
        return "🔑 Document Intelligence rejected the key (401). Check AZURE_OPENAI_API_KEY (or AZURE_DOCINTEL_KEY)."
    if isinstance(exc, ResourceNotFoundError):
        return "🔍 Document Intelligence endpoint not found (404). AZURE_AI_SERVICES_ENDPOINT should look like https://<name>.cognitiveservices.azure.com/"
    if isinstance(exc, ServiceRequestError):
        return "🌐 Could not reach Document Intelligence. Check AZURE_AI_SERVICES_ENDPOINT and your connection."
    if isinstance(exc, HttpResponseError):
        if exc.status_code == 429:
            return "⏳ Document Intelligence is busy (429). Wait a minute and try again."
        return f"⚠️ Document Intelligence error ({exc.status_code}): {exc.message}"
    if isinstance(exc, AuthenticationError):
        return "🔑 Key rejected (401). Check AZURE_OPENAI_API_KEY."
    if isinstance(exc, NotFoundError):
        return "🔍 Model not found (404). Check AZURE_OPENAI_DEPLOYMENT and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check your connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The model rejected the request (400): {exc.message}"
    return f"⚠️ {exc}"
