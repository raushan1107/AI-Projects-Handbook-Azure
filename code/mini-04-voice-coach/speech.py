"""
speech.py - the coach's voice (text to speech) and ears (speech to text),
using Azure AI Speech from your Foundry resource.

  speak()          text  -> MP3 bytes          (the coach asks the question aloud)
  transcribe_wav() WAV   -> text               (what the student said)
  speaking_stats() WAV + text -> pace, fillers (numbers we compute ourselves)
"""

import io
import os
import re
import tempfile
import threading
import wave

import azure.cognitiveservices.speech as speechsdk
from dotenv import load_dotenv

load_dotenv()

VOICES = {
    "Neerja (Indian English, female)": "en-IN-NeerjaNeural",
    "Prabhat (Indian English, male)": "en-IN-PrabhatNeural",
    "Ava (US English, female)": "en-US-AvaNeural",
}
FILLERS = ["um", "uh", "like", "basically", "actually", "you know", "i mean", "kind of", "sort of", "so yeah"]


# ---------------------------------------------------------------------------
# 1. Speech settings: the Speech SDK identifies your resource by key + REGION
# ---------------------------------------------------------------------------
def speech_config(language: str = "en-IN") -> speechsdk.SpeechConfig:
    key = os.getenv("AZURE_OPENAI_API_KEY", "").strip()
    region = os.getenv("AZURE_SPEECH_REGION", "").strip()
    if not key or not region:
        raise RuntimeError("Missing AZURE_OPENAI_API_KEY or AZURE_SPEECH_REGION in .env (see the M4 page, step 3).")
    config = speechsdk.SpeechConfig(subscription=key, region=region)
    config.speech_recognition_language = language  # en-IN understands Indian English accents best
    return config


def _raise_if_cancelled(result, what: str) -> None:
    """The Speech SDK reports failures as a 'Canceled' result, not an exception. Turn it into one."""
    if result.reason == speechsdk.ResultReason.Canceled:
        details = result.cancellation_details
        raise RuntimeError(f"{what} failed: {details.reason.name}. {details.error_details}")


# ---------------------------------------------------------------------------
# 2. Text to speech: the coach reads the question aloud
# ---------------------------------------------------------------------------
def speak(text: str, voice: str) -> bytes:
    config = speech_config()
    config.speech_synthesis_voice_name = voice
    config.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3)  # small file for the browser
    # audio_config=None means "give me the bytes" instead of playing on the server's speakers
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=config, audio_config=None)
    result = synthesizer.speak_text_async(text).get()
    _raise_if_cancelled(result, "Text to speech")
    return result.audio_data


# ---------------------------------------------------------------------------
# 3. Speech to text: transcribe a whole recorded answer
# ---------------------------------------------------------------------------
def check_wav(wav_bytes: bytes) -> float:
    """Confirm the recording is the format the SDK expects; return its length in seconds."""
    with wave.open(io.BytesIO(wav_bytes)) as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1 or w.getframerate() not in (8000, 16000):
            raise RuntimeError(
                f"Audio must be 16-bit mono WAV at 16 kHz (got {w.getframerate()} Hz, "
                f"{w.getnchannels()} channel(s)). Record in the app, or convert your file first.")
        return w.getnframes() / w.getframerate()


def transcribe_wav(wav_bytes: bytes, language: str = "en-IN", timeout: int = 180) -> str:
    """Continuous recognition: keeps listening across pauses until the file ends.

    recognize_once() would stop at the first pause - fine for a voice command,
    wrong for a two-minute interview answer.
    """
    check_wav(wav_bytes)
    # The SDK reads audio from a file path, so save the bytes to a temporary file first
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        path = tmp.name

    pieces, errors = [], []
    done = threading.Event()
    recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config(language),
                                            audio_config=speechsdk.audio.AudioConfig(filename=path))

    def on_recognized(evt):                       # fires once per sentence-like chunk
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech and evt.result.text:
            pieces.append(evt.result.text)

    def on_canceled(evt):                         # end of file is reported as a cancel too
        if evt.cancellation_details.reason == speechsdk.CancellationReason.Error:
            errors.append(evt.cancellation_details.error_details)
        done.set()

    recognizer.recognized.connect(on_recognized)
    recognizer.canceled.connect(on_canceled)
    recognizer.session_stopped.connect(lambda evt: done.set())

    try:
        recognizer.start_continuous_recognition()
        finished = done.wait(timeout=timeout)     # block until the file is fully processed
        recognizer.stop_continuous_recognition()
    finally:
        del recognizer                             # release the file before deleting it (Windows)
        try:
            os.remove(path)
        except OSError:
            pass                                   # still locked: the OS cleans temp files later

    if errors:
        raise RuntimeError(f"Speech to text failed: {errors[0]}")
    if not finished:
        raise RuntimeError("Speech to text timed out. Try a shorter answer.")
    return " ".join(pieces).strip()


# ---------------------------------------------------------------------------
# 4. Speaking stats: simple maths, no AI needed
# ---------------------------------------------------------------------------
def speaking_stats(transcript: str, seconds: float) -> dict:
    words = re.findall(r"[A-Za-z']+", transcript)
    text = " " + " ".join(words).lower() + " "
    fillers = {f: text.count(f" {f} ") for f in FILLERS if text.count(f" {f} ")}
    wpm = round(len(words) / (seconds / 60)) if seconds > 0 else 0
    if wpm == 0:
        pace = "No speech detected"
    elif wpm < 110:
        pace = "A little slow"
    elif wpm <= 165:
        pace = "Good pace"
    else:
        pace = "Too fast: slow down"
    return {"words": len(words), "seconds": round(seconds, 1), "wpm": wpm, "pace": pace, "fillers": fillers}
