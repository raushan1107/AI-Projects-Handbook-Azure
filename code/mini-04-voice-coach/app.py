"""
app.py - RR Skillverse Careers Interview Voice Coach (Streamlit UI only).

Run with:  streamlit run app.py
Flow: pick a question -> hear it -> record your answer -> transcript -> feedback.
"""

import streamlit as st

from coach import create_client, friendly_error, get_feedback, load_questions
from speech import VOICES, check_wav, speak, speaking_stats, transcribe_wav

st.set_page_config(page_title="Interview Voice Coach", page_icon="🎤", layout="wide")
st.title("🎤 Interview Voice Coach")
st.caption("RR Skillverse Careers · practise out loud, get honest feedback in seconds.")


@st.cache_resource
def load_coach():
    return create_client()


@st.cache_data(show_spinner=False)
def question_audio(text: str, voice: str) -> bytes:
    """Cache the spoken question: the same text + voice is only synthesised (and billed) once."""
    return speak(text, voice)


try:
    client, deployment = load_coach()
    questions = load_questions()
except Exception as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# 1. Choose role, question and voice
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Practice set-up")
    role = st.selectbox("Target role", list(questions))
    question = st.radio("Question", questions[role])
    voice_label = st.selectbox("Coach's voice", list(VOICES))
    st.caption("Tip: answer in 60–120 seconds. For stories, use STAR: Situation, Task, Action, Result.")

st.subheader("1 · Listen to the question")
st.markdown(f"> **{question}**")
try:
    st.audio(question_audio(question, VOICES[voice_label]), format="audio/mp3")
except Exception as exc:
    st.warning(f"Couldn't create the spoken question. You can still read it above. {friendly_error(exc)}")

# ---------------------------------------------------------------------------
# 2. Answer by voice (or by typing, if you have no microphone)
# ---------------------------------------------------------------------------
st.subheader("2 · Answer out loud")
mode = st.radio("How will you answer?", ["🎙️ Speak", "⌨️ Type (no microphone)"], horizontal=True)

transcript, stats = None, None
if mode.startswith("🎙️"):
    recording = st.audio_input("Press the mic, answer, then press stop", sample_rate=16000)
    if recording is not None and st.button("Transcribe and get feedback", type="primary"):
        wav = recording.getvalue()
        try:
            seconds = check_wav(wav)
            with st.spinner("Listening to your answer..."):
                transcript = transcribe_wav(wav)
            stats = speaking_stats(transcript, seconds)
        except Exception as exc:
            st.error(friendly_error(exc))
            st.stop()
else:
    typed = st.text_area("Type your answer as you would say it", height=160)
    if typed.strip() and st.button("Get feedback", type="primary"):
        transcript = typed.strip()
        # Assume a typical speaking speed of 140 words per minute, so the pace looks normal
        stats = speaking_stats(transcript, len(transcript.split()) / 140 * 60)

if transcript is None:
    st.stop()
if not transcript:
    st.warning("No speech was recognised. Check your microphone and speak a little louder.")
    st.stop()

# ---------------------------------------------------------------------------
# 3. Show transcript, delivery stats and AI feedback
# ---------------------------------------------------------------------------
st.subheader("3 · Your feedback")
left, right = st.columns([1, 1.3])
with left:
    st.markdown("**What we heard**")
    st.info(transcript)
    a, b, c = st.columns(3)
    a.metric("Words / min", stats["wpm"], help="120–160 is comfortable for interviews")
    b.metric("Length", f"{stats['seconds']} s")
    c.metric("Filler words", sum(stats["fillers"].values()))
    st.caption(f"Pace: **{stats['pace']}**" + (f" · fillers: {stats['fillers']}" if stats["fillers"] else ""))

with right:
    try:
        with st.spinner("Coach is thinking..."):
            fb, tokens = get_feedback(client, deployment, role, question, transcript, stats)
    except Exception as exc:
        st.error(friendly_error(exc))
        st.stop()

    st.metric("Score", f"{fb.score} / 10")
    star = fb.star.model_dump()
    st.markdown("**STAR check:** " + "  ".join(f"{'✅' if ok else '⬜'} {part.title()}" for part, ok in star.items()))
    st.markdown("**Strengths**\n" + "\n".join(f"- {s}" for s in fb.strengths))
    st.markdown("**Improve next time**\n" + "\n".join(f"- {s}" for s in fb.improvements))
    with st.expander("💡 A stronger version of YOUR answer"):
        st.write(fb.stronger_answer)
    st.markdown(f"**Likely follow-up:** _{fb.follow_up_question}_")
    st.caption(f"{tokens} tokens")
