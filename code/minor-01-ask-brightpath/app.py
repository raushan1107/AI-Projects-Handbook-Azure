"""
app.py - Ask BrightPath: a help desk that answers from BrightPath's own documents, with citations.

Run first:  python ingest.py     (builds the search index)
Then:       streamlit run app.py
Each question: rewrite (if follow-up) -> retrieve chunks -> stream a cited answer -> check citations.
"""

import streamlit as st

from rag import MODES, NOT_FOUND, check_citations, friendly_error, retrieve, rewrite_query, stream_answer
from settings import get_settings, openai_client, search_client

st.set_page_config(page_title="Ask BrightPath", page_icon="🎓", layout="wide")


@st.cache_resource
def load_clients():
    settings = get_settings()          # query key only: this app can search but never change the index
    return search_client(settings), openai_client(settings), settings


try:
    search, oai, settings = load_clients()
except Exception as exc:
    st.error(str(exc))
    st.stop()

with st.sidebar:
    st.header("Ask BrightPath")
    view = st.radio("View", ["💬 Ask", "🔬 Compare retrieval"])
    mode = st.selectbox("Retrieval mode", MODES, help="hybrid = keyword + vector, merged")
    semantic = st.checkbox("Semantic ranker", disabled=mode == "vector",
                           help="Re-orders keyword/hybrid results with a language model. Must be enabled on your search service.")
    top = st.slider("Chunks to retrieve", 3, 8, 5)
    if st.button("🧹 New conversation", width="stretch"):
        st.session_state.messages = []
    usage = st.session_state.get("last_usage")
    if usage:
        st.metric("Tokens, last answer", usage["total"], help=f"Input {usage['input']} + output {usage['output']}")


def show_sources(msg: dict) -> None:
    """Show which chunks were retrieved, and which of them the answer actually cited."""
    if msg.get("query") and msg["query"] != msg.get("question"):
        st.caption(f"🔎 Searched for: _{msg['query']}_")
    if msg.get("invalid"):
        st.warning(f"The answer cites source(s) {msg['invalid']} that don't exist. Treat it with care.")
    if msg.get("sources"):
        with st.expander(f"📚 Sources ({len(msg['cited'])} cited of {len(msg['sources'])} retrieved)"):
            for i, c in enumerate(msg["sources"], start=1):
                mark = "✅ cited" if i in msg["cited"] else "not cited"
                reranker = f" · reranker {c['reranker']:.2f}" if c["reranker"] is not None else ""
                st.markdown(f"**[{i}] {c['title']} › {c['section']}** · `{c['source']}` · score {c['score']}{reranker} · {mark}")
                st.caption(c["content"].split("\n\n", 1)[-1][:400])


# ---------------------------------------------------------------------------
# View 1: the help desk chat
# ---------------------------------------------------------------------------
if view == "💬 Ask":
    st.title("🎓 Ask BrightPath")
    st.caption("Answers come only from BrightPath's documents, with numbered sources you can check.")
    st.session_state.setdefault("messages", [])

    with st.chat_message("assistant"):
        st.write("Hi! Ask me about fees, refunds, scholarships, attendance, placements or campus rules.")
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg["role"] == "assistant":
                show_sources(msg)

    if question := st.chat_input("e.g. Can I get a refund if I leave in week 2?"):
        # The model only sees role + content: no sources or scores from earlier turns
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            usage = {}
            try:
                with st.spinner("Searching BrightPath's documents..."):
                    query = rewrite_query(oai, settings["chat_deployment"], history, question)
                    chunks = retrieve(search, oai, settings["embedding_deployment"], query, mode, top, semantic)
                if chunks:
                    answer = st.write_stream(stream_answer(oai, settings["chat_deployment"], query, chunks, history, usage))
                else:
                    answer = NOT_FOUND          # nothing retrieved: don't even ask the model
                    st.write(answer)
            except Exception as exc:
                st.error(friendly_error(exc))
                st.stop()
        cited, invalid = check_citations(answer, len(chunks))
        st.session_state.messages += [
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer, "question": question, "query": query,
             "sources": [] if NOT_FOUND in answer else chunks, "cited": cited, "invalid": invalid},
        ]
        st.session_state.last_usage = usage or None
        st.rerun()

# ---------------------------------------------------------------------------
# View 2: compare retrieval modes on the same question
# ---------------------------------------------------------------------------
else:
    st.title("🔬 Compare retrieval")
    st.caption("Same question, three ways to search. Which mode puts the right chunk first?")
    question = st.text_input("Question", "My family earns very little. What financial help can I get?")
    if st.button("Compare", type="primary") and question.strip():
        columns = st.columns(len(MODES))
        for column, m in zip(columns, MODES):
            with column:
                st.subheader(m + (" + semantic" if semantic and m != "vector" else ""))
                try:
                    results = retrieve(search, oai, settings["embedding_deployment"], question, m, top, semantic)
                except Exception as exc:
                    st.error(friendly_error(exc))
                    continue
                for i, c in enumerate(results, start=1):
                    st.markdown(f"**{i}.** `{c['source']}`  \n{c['section']} · {c['score']}")
