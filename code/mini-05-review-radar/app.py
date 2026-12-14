"""
app.py - ShopNest Review Radar (Streamlit UI only).

Run with:  streamlit run app.py
Flow: load reviews -> Azure AI Language pipeline -> dashboard -> LLM summary and comparison.
"""

import time

import pandas as pd
import streamlit as st

from insights import SENTIMENT_COLOURS, SENTIMENTS, agreement, aspect_table, headline_numbers, sentiment_by_product, top_key_phrases
from language import analyse_reviews, create_language_client, get_settings, load_reviews
from llm import create_client, friendly_error, label_reviews, summarise_product

st.set_page_config(page_title="Review Radar", page_icon="📡", layout="wide")
st.title("📡 Review Radar")
st.caption("ShopNest · what customers love, what is going wrong, and what to fix first.")

VERDICT = {"healthy": "🟢 Healthy", "watch": "🟡 Watch", "at risk": "🔴 At risk"}


@st.cache_resource
def load_clients():
    settings = get_settings()
    return create_language_client(settings), create_client(settings), settings["deployment"]


@st.cache_data(show_spinner=False)
def run_pipeline(_language_client, csv_bytes: bytes | None) -> tuple[list[dict], float]:
    """Cached on the file's bytes: the same reviews are only analysed (and billed) once.
    The leading underscore tells Streamlit not to try to hash the client."""
    start = time.perf_counter()
    results = analyse_reviews(_language_client, load_reviews(csv_bytes))
    return results, round(time.perf_counter() - start, 1)


try:
    language_client, llm_client, deployment = load_clients()
except Exception as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# 1. Choose the reviews and run the Language pipeline
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Reviews")
    source = st.radio("Data", ["ShopNest sample (36 reviews)", "Upload my own CSV"])
    csv_bytes = None
    if source.startswith("Upload"):
        upload = st.file_uploader("CSV with review_id, sku, product, rating, text", type="csv")
        if upload is None:
            st.stop()
        csv_bytes = upload.getvalue()
    analyse = st.button("Analyse reviews", type="primary", width="stretch")
    st.caption("Personal details are masked BEFORE any other step. The AI model never sees them.")

try:
    reviews = load_reviews(csv_bytes)
except Exception as exc:
    st.error(f"Could not read the reviews: {exc}")
    st.stop()

if analyse:
    try:
        with st.spinner(f"Azure AI Language is reading {len(reviews)} reviews..."):
            results, seconds = run_pipeline(language_client, csv_bytes)
    except Exception as exc:
        st.error(friendly_error(exc))
        st.stop()
    st.session_state.update(results=results, seconds=seconds, labels=None, summaries={})

if "results" not in st.session_state:
    st.info(f"{len(reviews)} reviews loaded for {len({r['product'] for r in reviews})} products. "
            "Press **Analyse reviews** in the sidebar.")
    with st.expander("Raw input (contains personal details)"):
        st.dataframe(pd.DataFrame(reviews), hide_index=True, width="stretch")
    st.stop()

results = st.session_state.results
numbers = headline_numbers(results)
dashboard, explorer, summary_tab, compare_tab = st.tabs(
    ["📊 Dashboard", "🔎 Reviews", "🧠 Product summary", "⚖️ Language vs LLM"])

# ---------------------------------------------------------------------------
# 2. Dashboard
# ---------------------------------------------------------------------------
with dashboard:
    a, b, c, d, e = st.columns(5)
    a.metric("Reviews analysed", numbers["analysed"])
    b.metric("Positive", f"{numbers['positive_pct']}%")
    c.metric("Negative", f"{numbers['negative_pct']}%")
    d.metric("Had personal details", numbers["with_pii"], help="Masked before analysis")
    e.metric("Languages", len(numbers["languages"]), help=", ".join(numbers["languages"]))
    if numbers["skipped"]:
        st.warning(f"{numbers['skipped']} review(s) skipped. See the Reviews tab for the reason.")

    st.subheader("Sentiment by product")
    st.caption("Number of reviews. Products with the largest share of negative reviews are at the top.")
    table = sentiment_by_product(results)
    # horizontal=True puts "x" (the products) on the vertical axis, so the labels swap too.
    # sort=False keeps our worst-first order instead of sorting products A to Z.
    st.bar_chart(table, x="product", y=SENTIMENTS, color=SENTIMENT_COLOURS, horizontal=True,
                 stack=True, sort=False, x_label="", y_label="Reviews",
                 alt="Stacked bar chart of review sentiment per product")
    with st.expander("Show as a table"):
        st.dataframe(table, hide_index=True, width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("What people talk about")
        st.dataframe(top_key_phrases(results), hide_index=True, width="stretch")
    with right:
        st.subheader("Liked and disliked aspects")
        st.dataframe(aspect_table(results).head(12), hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# 3. Review explorer: what the pipeline produced for each review
# ---------------------------------------------------------------------------
with explorer:
    f1, f2 = st.columns(2)
    products = sorted({r["product"] for r in results})
    pick = f1.selectbox("Product", ["All products", *products])
    moods = f2.multiselect("Sentiment", [*SENTIMENTS, "skipped"], default=[*SENTIMENTS, "skipped"])
    for r in results:
        if pick != "All products" and r["product"] != pick:
            continue
        if (r["sentiment"] or "skipped") not in moods:
            continue
        with st.container(border=True):
            stars = "★" * (r["rating"] or 0) + "☆" * (5 - (r["rating"] or 0))
            st.markdown(f"**{r['review_id']}** · {r['product']} · {stars}")
            if r["error"]:
                st.warning(r["error"])
                continue
            st.write(r["redacted_text"])
            facts = [f"Sentiment: **{r['sentiment']}**", f"Language: {r['language_name']} ({r['language_confidence']})"]
            facts += [f"🔒 {category}" for category in r["pii"]]
            st.caption(" · ".join(facts))
            if r["aspects"]:
                st.caption("Aspects: " + "; ".join(
                    f"{x['target']} → {', '.join(x['assessments'])} ({x['sentiment']})" for x in r["aspects"]))

# ---------------------------------------------------------------------------
# 4. Product summary written by the model, grounded in the Language results
# ---------------------------------------------------------------------------
with summary_tab:
    product = st.selectbox("Summarise which product?", products)
    if st.button("Write summary", type="primary"):
        aspects = aspect_table(results, product)
        phrases = top_key_phrases(results, product, limit=8)
        try:
            with st.spinner("Writing the summary..."):
                st.session_state.summaries[product] = summarise_product(
                    llm_client, deployment, product, results,
                    aspects[["aspect", "positive", "negative"]].to_csv(index=False, header=False),
                    ", ".join(phrases["key phrase"]))
        except Exception as exc:
            st.error(friendly_error(exc))

    if product in st.session_state.summaries:
        summary, tokens = st.session_state.summaries[product]
        st.markdown(f"### {VERDICT[summary.verdict]}")
        st.markdown(f"**{summary.one_line}**")
        p, c, x = st.columns(3)
        p.markdown("**Customers like**\n" + "\n".join(f"- {s}" for s in summary.praise))
        c.markdown("**Customers report**\n" + "\n".join(f"- {s}" for s in summary.complaints))
        x.markdown("**Do next**\n" + "\n".join(f"- {s}" for s in summary.actions))
        st.caption(f"{tokens} tokens · written from redacted reviews only")

# ---------------------------------------------------------------------------
# 5. Compare: purpose-built Language service vs a general LLM
# ---------------------------------------------------------------------------
with compare_tab:
    st.write("Same redacted reviews, two ways to label sentiment. Where do they disagree, and why?")
    if st.button("Ask the LLM to label every review"):
        try:
            with st.spinner("Labelling..."):
                st.session_state.labels = label_reviews(llm_client, deployment, [r for r in results if r["sentiment"]])
        except Exception as exc:
            st.error(friendly_error(exc))

    if st.session_state.labels:
        labels, tokens, llm_seconds = st.session_state.labels
        df, pct = agreement(results, labels)
        m1, m2, m3 = st.columns(3)
        m1.metric("Agreement", f"{pct}%")
        m2.metric("Language service time", f"{st.session_state.seconds} s", help="All 4 steps, all reviews")
        m3.metric("LLM time", f"{llm_seconds} s", help=f"{tokens} tokens")
        st.markdown("**Where they disagree**")
        st.dataframe(df[~df["agree"]].drop(columns="agree"), hide_index=True, width="stretch")
        with st.expander("All reviews"):
            st.dataframe(df, hide_index=True, width="stretch")
