"""
coach.py - the interview coach's brain: structured feedback on one answer.
"""

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import APIConnectionError, AuthenticationError, BadRequestError, NotFoundError, OpenAI, RateLimitError
from pydantic import BaseModel, Field

load_dotenv()
HERE = Path(__file__).parent


class StarCheck(BaseModel):
    """STAR is the standard way to answer behavioural questions."""
    situation: bool = Field(description="Did the answer set the scene (where, when, context)?")
    task: bool = Field(description="Did it say what the candidate had to achieve?")
    action: bool = Field(description="Did it describe what the candidate personally did?")
    result: bool = Field(description="Did it give an outcome, ideally with a number?")


class AnswerFeedback(BaseModel):
    score: int = Field(description="Overall score from 1 (weak) to 10 (excellent) for a fresher-level interview.")
    star: StarCheck
    strengths: list[str] = Field(description="2 to 3 specific things done well, quoting the candidate's words where possible.")
    improvements: list[str] = Field(description="2 to 3 specific, actionable improvements.")
    stronger_answer: str = Field(description="The candidate's own answer rewritten to be stronger, under 120 words, using ONLY facts they mentioned.")
    follow_up_question: str = Field(description="One follow-up question a real interviewer would ask next.")


def load_questions() -> dict:
    return json.loads((HERE / "data" / "questions.json").read_text(encoding="utf-8"))


def create_client() -> tuple[OpenAI, str]:
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
    key = os.getenv("AZURE_OPENAI_API_KEY", "").strip()
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "").strip()
    if not (endpoint and key and deployment):
        raise RuntimeError("Missing AZURE_OPENAI_ENDPOINT / _API_KEY / _DEPLOYMENT in .env.")
    return OpenAI(base_url=endpoint.rstrip("/") + "/openai/v1/", api_key=key), deployment


COACH_PROMPT = (HERE / "prompts" / "coach.md").read_text(encoding="utf-8")


def get_feedback(client: OpenAI, deployment: str, role: str, question: str,
                 transcript: str, stats: dict) -> tuple[AnswerFeedback, int]:
    """Send the question, the transcript and the measured speaking stats; get structured feedback."""
    answer_block = (
        f"Target role: {role}\n"
        f"Interview question: {question}\n"
        f"Candidate's spoken answer (speech-to-text transcript): {transcript}\n"
        f"Measured delivery: {stats['wpm']} words per minute ({stats['pace']}), "
        f"{stats['seconds']} seconds, filler words: {stats['fillers'] or 'none'}"
    )
    response = client.responses.parse(
        model=deployment,
        instructions=COACH_PROMPT,
        input=answer_block,
        text_format=AnswerFeedback,
        temperature=0.3,
        max_output_tokens=900,
        store=False,
    )
    if response.output_parsed is None:
        raise ValueError("The model did not return feedback (refusal or answer too long).")
    return response.output_parsed, response.usage.total_tokens


def friendly_error(exc: Exception) -> str:
    text = str(exc)
    # Speech SDK errors arrive as text, so look for the 401 status as a whole word only
    if isinstance(exc, AuthenticationError) or "AuthenticationFailure" in text or re.search(r"\b401\b", text):
        return "🔑 Key rejected (401). Check AZURE_OPENAI_API_KEY, and for Speech also AZURE_SPEECH_REGION."
    if isinstance(exc, NotFoundError):
        return "🔍 Model not found (404). Check AZURE_OPENAI_DEPLOYMENT and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, RateLimitError):
        return "⏳ Too many requests (429). Wait 30 seconds and try again."
    if isinstance(exc, APIConnectionError):
        return "🌐 Could not reach Azure OpenAI. Check your connection and AZURE_OPENAI_ENDPOINT."
    if isinstance(exc, BadRequestError):
        return f"⚠️ The model rejected the request (400): {exc.message}"
    if "ConnectionFailure" in text or "Connection failed" in text:
        return "🌐 Could not reach Azure AI Speech. Check AZURE_SPEECH_REGION (for example eastus2) and your connection."
    return f"⚠️ {exc}"
