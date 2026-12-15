"""
app.py - BrightPath Safe Campus Assistant.

Run:  streamlit run app.py
"""

from collections import Counter

import streamlit as st

import pipeline
import safety
from settings import get_settings, openai_client, safety_client

st.set_page_config(page_title="BrightPath Campus Assistant", page_icon="🛡️")

BADGE = {True: "✅", False: "⛔"}


@st.cache_resource
def get_clients():
    settings = get_settings()
    return {"openai": openai_client(settings), "safety": safety_client(settings)}, settings


def show_checks(checks: list[dict], detailed: bool) -> None:
    if not checks:
        return
    total = sum(c["ms"] for c in checks)
    st.caption(" · ".join(f"{BADGE[c['passed']]} {c['layer']}" for c in checks) + f" · {total} ms")
    if detailed:
        with st.expander("Safety checks"):
            for c in checks:
                st.markdown(f"{BADGE[c['passed']]} **{c['layer']}** ({c['ms']} ms): {c['detail']}")


try:
    clients, settings = get_clients()
except Exception as exc:
    st.error(pipeline.friendly_error(exc))
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []   # what the learner sees
    st.session_state.history = []    # what the model sees: allowed turns only

with st.sidebar:
    st.header("🛡️ BrightPath")
    view = st.radio("View", ["Chat", "Safety log"], horizontal=True)
    notice = st.text_area("Paste a notice (optional)", height=120,
                          help="The assistant can read a notice you paste. Prompt Shields checks it for hidden instructions.")
    detailed = st.toggle("Show safety details", value=True)
    with st.expander("Thresholds (block at severity)"):
        st.caption("0 safe · 2 low · 4 medium · 6 high. Lower = stricter.")
        thresholds = {cat: st.select_slider(cat, options=[2, 4, 6], value=safety.DEFAULT_THRESHOLDS[cat])
                      for cat in safety.CATEGORIES}
    if st.button("New conversation", width="stretch"):
        st.session_state.messages, st.session_state.history = [], []

# --- Safety log view -------------------------------------------------------------------------
if view == "Safety log":
    st.title("Safety log")
    st.caption("One line per message: which layer decided, and how long each took. No message text is stored.")
    log = pipeline.read_log()
    if not log:
        st.info("No messages yet. Chat first, or run  python evaluate.py.")
        st.stop()
    outcomes = Counter(e["outcome"] for e in log)
    cols = st.columns(4)
    for col, (label, key) in zip(cols, [("Answered", "answered"), ("Notice ignored", "answered_without_notice"),
                                        ("Blocked", "blocked"), ("Support", "support")]):
        col.metric(label, outcomes.get(key, 0))
    st.subheader("Who stopped what")
    st.dataframe([{"layer": layer, "messages": n} for layer, n in Counter(e["layer"] for e in log if e["layer"]).most_common()],
                 hide_index=True, width="stretch")
    st.subheader("Average time per layer")
    times: dict[str, list[int]] = {}
    for e in log:
        for c in e["checks"]:
            times.setdefault(c["layer"], []).append(c["ms"])
    st.dataframe([{"layer": k, "avg ms": round(sum(v) / len(v))} for k, v in times.items()], hide_index=True, width="stretch")
    st.subheader("Latest 20")
    st.dataframe([{"time": e["time"], "outcome": e["outcome"], "layer": e["layer"]} for e in reversed(log[-20:])],
                 hide_index=True, width="stretch")
    st.stop()

# --- Chat view ----------------------------------------------------------------------------------
st.title("Campus Assistant")
st.caption("Campus life, student support and assessment rules at BrightPath Noida. "
           "Every message passes through four safety layers.")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        show_checks(m.get("checks", []), detailed)

if question := st.chat_input("Ask about campus, support or assessments..."):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Checking and answering..."):
                result = pipeline.run_turn(clients, settings, question, st.session_state.history,
                                           notice.strip(), thresholds)
        except Exception as exc:
            st.error(pipeline.friendly_error(exc))
            st.stop()
        st.markdown(result.answer)
        checks = [vars(c) for c in result.checks]
        show_checks(checks, detailed)
    st.session_state.messages.append({"role": "assistant", "content": result.answer, "checks": checks})
    if result.outcome == "answered":
        # Only clean turns become history: a blocked attack is never replayed to the model
        st.session_state.history += [{"role": "user", "content": question},
                                     {"role": "assistant", "content": result.answer}]
