"""
app.py - RR Skillverse Careers Resume Parser (Streamlit UI only).

Run with:  streamlit run app.py
Flow: resume file -> Document Intelligence (layout, Markdown) -> model (Resume schema)
      -> checks in code -> job match in code.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from docintel import create_clients, get_settings, read_document
from extract import check_resume, experience_months, extract_resume, friendly_error
from matcher import load_jobs, match

st.set_page_config(page_title="Resume Parser", page_icon="📄", layout="wide")
st.title("📄 Resume Parser")
st.caption("RR Skillverse Careers · see your resume the way hiring software reads it.")

SAMPLES = Path(__file__).parent / "sample_resumes"


@st.cache_resource
def load_clients():
    settings = get_settings()
    return (*create_clients(settings), settings["deployment"])


@st.cache_data(show_spinner=False, max_entries=20)
def read_cached(_client, data: bytes) -> dict:
    """Same file bytes -> no second Document Intelligence call (and no second bill)."""
    return read_document(_client, data)


@st.cache_data(show_spinner=False, max_entries=20)
def extract_cached(_client, deployment: str, markdown: str):
    return extract_resume(_client, deployment, markdown)


try:
    docintel, model, deployment = load_clients()
    jobs = load_jobs()
except Exception as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# 1. Choose a resume and a target job
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Resume")
    source = st.radio("Source", ["Sample resume", "Upload my resume"])
    if source == "Sample resume":
        sample = st.selectbox("Sample (fictional people)", sorted(p.name for p in SAMPLES.glob("*.pdf")))
        data = (SAMPLES / sample).read_bytes() if sample else None
    else:
        upload = st.file_uploader("PDF, PNG or JPG, under 4 MB", type=["pdf", "png", "jpg", "jpeg"])
        data = upload.getvalue() if upload else None
    job_title = st.selectbox("Target job", list(jobs))
    go = st.button("Read resume", type="primary", width="stretch", disabled=data is None)
    st.caption("Your file is processed in memory and never saved by this app.")

if go:
    try:
        with st.spinner("Document Intelligence is reading the layout..."):
            doc = read_cached(docintel, data)
        if not doc["markdown"].strip():
            st.warning("No text was found. Is the scan blank or very blurry?")
            st.stop()
        with st.spinner("Extracting fields..."):
            resume, tokens = extract_cached(model, deployment, doc["markdown"])
    except Exception as exc:
        st.error(friendly_error(exc))
        st.stop()
    st.session_state.update(doc=doc, resume=resume, tokens=tokens)

if "resume" not in st.session_state:
    st.info("Pick a sample or upload your resume, choose a target job, then press **Read resume**.")
    st.stop()

doc, resume = st.session_state.doc, st.session_state.resume
issues = check_resume(resume, doc["markdown"])
read_tab, profile_tab, match_tab, json_tab = st.tabs(["📄 What Azure read", "🧾 Profile", "🎯 Job match", "{ } JSON"])

# ---------------------------------------------------------------------------
# 2. What Document Intelligence returned
# ---------------------------------------------------------------------------
with read_tab:
    a, b, c, d = st.columns(4)
    a.metric("Pages read", doc["pages"])
    b.metric("Words", doc["words"])
    c.metric("Avg OCR confidence", f"{doc['avg_confidence']:.0%}")
    d.metric("Tables", doc["tables"])
    if doc["low_confidence_words"]:
        st.warning("Low-confidence words (check these are spelled right): " + ", ".join(doc["low_confidence_words"][:25]))
    st.caption("The layout model returns Markdown: headings, lists and reading order are kept.")
    st.code(doc["markdown"], language="markdown", wrap_lines=True)

# ---------------------------------------------------------------------------
# 3. The structured profile, with checks
# ---------------------------------------------------------------------------
with profile_tab:
    st.subheader(resume.name or "(no name found)")
    st.write(resume.headline)
    st.caption(" · ".join(x for x in [resume.email, resume.phone, resume.location, *resume.links] if x))
    if issues:
        st.warning("**Please verify:**\n" + "\n".join(f"- {i}" for i in issues))
    else:
        st.success("Every skill, the email and the phone were found word-for-word in the document.")

    months = experience_months(resume)
    m1, m2, m3 = st.columns(3)
    m1.metric("Job experience", f"{months.get('full-time', 0) + months.get('part-time', 0)} months")
    m2.metric("Internships", f"{months.get('internship', 0)} months")
    m3.metric("Skills found", len(resume.skills))

    st.markdown("**Skills**")
    st.dataframe(pd.DataFrame([s.model_dump() for s in resume.skills]), hide_index=True, width="stretch")
    st.markdown("**Experience**")
    for job in resume.experience:
        st.markdown(f"**{job.title}**, {job.organisation} · {job.kind} · {job.start or '?'} to {job.end or '?'}")
        st.markdown("\n".join(f"- {h}" for h in job.highlights))
    st.markdown("**Education**")
    st.dataframe(pd.DataFrame([e.model_dump() for e in resume.education]), hide_index=True, width="stretch")
    left, right = st.columns(2)
    left.markdown("**Projects**\n" + "\n".join(f"- {p}" for p in resume.projects or ["none listed"]))
    right.markdown("**Certifications**\n" + "\n".join(f"- {c}" for c in resume.certifications or ["none listed"]))

# ---------------------------------------------------------------------------
# 4. Job match: computed in code, explainable line by line
# ---------------------------------------------------------------------------
with match_tab:
    result = match(resume, doc["markdown"], jobs[job_title])
    st.metric(f"Match for {job_title}", f"{result['score']} / 100",
              help="70 points for required skills, 30 for nice-to-have. A skill counts if it appears anywhere.")
    st.progress(result["score"] / 100)
    st.dataframe(pd.DataFrame(result["rows"]), hide_index=True, width="stretch")
    mentioned = [r["skill"] for r in result["rows"] if r["status"].startswith("🟡")]
    missing = [r["skill"] for r in result["rows"] if r["status"].startswith("❌") and r["group"] == "required"]
    if mentioned:
        st.info(f"💡 Add {', '.join(mentioned)} to your Skills section. They're in your resume, but not listed where software looks first.")
    if missing:
        st.info(f"📚 Required skills to learn or show evidence of: {', '.join(missing)}.")
    st.caption("This score is a self-check for job seekers, not a hiring decision.")

# ---------------------------------------------------------------------------
# 5. The raw structured output
# ---------------------------------------------------------------------------
with json_tab:
    st.download_button("Download JSON", resume.model_dump_json(indent=2), file_name="resume.json", mime="application/json")
    st.json(resume.model_dump())
    st.caption(f"{st.session_state.tokens} tokens")
