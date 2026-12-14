"""
app.py - the web page for BrightPath's Course Advisor.

Run it with:  streamlit run app.py
Streamlit re-runs this whole file from top to bottom every time the user
does something (sends a message, moves a slider). st.session_state is how we
remember things, such as the chat history, between those re-runs.
"""

import streamlit as st

from advisor import (
    build_instructions,
    create_client,
    friendly_error,
    get_settings,
    stream_reply,
)

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(page_title="BrightPath Course Advisor", page_icon="🎓")
st.title("🎓 BrightPath Course Advisor")
st.caption("Tell me your background and goal, and I'll suggest the right course.")

# ---------------------------------------------------------------------------
# One-time setup, cached so it runs once, not on every re-run
# ---------------------------------------------------------------------------
@st.cache_resource
def load_advisor():
    settings = get_settings()
    return create_client(settings), settings["deployment"], build_instructions()

try:
    client, deployment, instructions = load_advisor()
except Exception as exc:  # missing .env values, missing files, etc.
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    temperature = st.slider(
        "Creativity (temperature)", min_value=0.0, max_value=1.5, value=0.4, step=0.1,
        help="Low = focused, consistent answers. High = more varied wording.",
    )
    if st.button("🧹 New conversation"):
        st.session_state.messages = []
        st.session_state.last_usage = {}
    usage = st.session_state.get("last_usage", {})
    if usage:
        st.metric("Tokens used by last answer", usage["total"],
                  help=f"Input {usage['input']} + output {usage['output']}")
    st.caption(f"Model deployment: `{deployment}`")

# ---------------------------------------------------------------------------
# Chat history: create it on first run, then redraw it on every re-run
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# The greeting is shown on screen but is not part of the history sent to the model
with st.chat_message("assistant"):
    st.write("Hi! 👋 I'm the BrightPath course advisor. What do you study or work in now, "
             "and what job would you like next?")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# ---------------------------------------------------------------------------
# Handle a new message
# ---------------------------------------------------------------------------
if question := st.chat_input("e.g. I'm a BCom student and want to get into data analytics"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        usage = {}
        try:
            answer = st.write_stream(
                stream_reply(client, deployment, instructions,
                             st.session_state.messages, temperature, usage)
            )
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.session_state.last_usage = usage
        except Exception as exc:
            st.session_state.messages.pop()  # forget the question that failed
            st.error(friendly_error(exc))
            st.stop()                        # keep the error on screen
    st.rerun()  # redraw so the sidebar shows the latest token count
