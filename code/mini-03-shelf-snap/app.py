"""
app.py - ShopNest Shelf Snap (Streamlit UI only).

Run with:  streamlit run app.py
Pick a sample photo, upload your own, or use your camera. Then compare what
the multimodal model understands with what Azure AI Vision OCR reads.
"""

import json
from pathlib import Path

import streamlit as st

from schema import check_tags
from vision import (
    compare_text,
    create_clients,
    describe_image,
    draw_boxes,
    friendly_error,
    get_settings,
    prepare_image,
    read_text,
)

st.set_page_config(page_title="ShopNest Shelf Snap", page_icon="📸", layout="wide")
st.title("📸 ShopNest Shelf Snap")
st.caption("Turn a product photo into catalogue tags, alt text and exact label text.")


@st.cache_resource
def load_clients():
    settings = get_settings()
    model_client, vision_client = create_clients(settings)
    return model_client, vision_client, settings["deployment"]


try:
    model_client, vision_client, deployment = load_clients()
except Exception as exc:
    st.error(str(exc))
    st.stop()

# ---------------------------------------------------------------------------
# Choose a photo
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Photo")
    source = st.radio("Source", ["Sample photo", "Upload", "Camera"])
    raw = None
    if source == "Sample photo":
        samples = sorted(Path(__file__).parent.joinpath("sample_images").glob("*.png"))
        if not samples:
            st.warning("No samples yet. Run: python make_sample_images.py")
        else:
            pick = st.selectbox("Sample", samples, format_func=lambda p: p.stem)
            raw = pick.read_bytes()
    elif source == "Upload":
        upload = st.file_uploader("JPG or PNG", type=["jpg", "jpeg", "png"])
        raw = upload.getvalue() if upload else None
    else:
        shot = st.camera_input("Point at a product label")
        raw = shot.getvalue() if shot else None

    st.header("Settings")
    detail = st.radio("Image detail sent to the model", ["low", "high"], index=1,
                      help="low = cheapest, blurry view. high = sharper view for reading text, more tokens.")

if raw is None:
    st.info("Choose a photo in the sidebar to begin.")
    st.stop()

image = prepare_image(raw)

# ---------------------------------------------------------------------------
# Analyse
# ---------------------------------------------------------------------------
col_photo, col_model, col_ocr = st.columns([1, 1.2, 1])
with col_photo:
    st.subheader("Photo")
    st.image(image, width="stretch")
    go = st.button("🔍 Analyse photo", type="primary", width="stretch")

if not go:
    st.stop()

with col_model:
    st.subheader("🤖 Multimodal model")
    try:
        with st.spinner("Looking at the photo..."):
            tags, tokens = describe_image(model_client, deployment, image, detail)
        issues = check_tags(tags)
        if issues:
            st.warning("Needs a check:\n- " + "\n- ".join(issues))
        else:
            st.success(f"Ready for the catalogue · {tokens} tokens")
        st.markdown(f"**{tags.product_type}** · {tags.category}")
        st.write("**Alt text:**", tags.alt_text)
        st.write("**Tags:**", ", ".join(tags.search_tags))
        st.json(tags.model_dump(), expanded=False)
        st.download_button("⬇️ Download tags.json", json.dumps(tags.model_dump(), indent=2),
                           file_name="tags.json", mime="application/json")
    except Exception as exc:
        tags = None
        st.error(friendly_error(exc))

with col_ocr:
    st.subheader("🔤 Azure AI Vision OCR")
    try:
        with st.spinner("Reading printed text..."):
            lines = read_text(vision_client, image)
        if lines:
            st.image(draw_boxes(image, lines), caption="Green = confident, amber = check",
                     width="stretch")
            st.dataframe([{"text": l["text"], "confidence": l["confidence"]} for l in lines],
                         width="stretch", hide_index=True)
        else:
            st.info("No printed text found in this photo.")
    except Exception as exc:
        lines = None
        st.error(friendly_error(exc))

# ---------------------------------------------------------------------------
# Compare the two readers
# ---------------------------------------------------------------------------
if tags is not None and lines is not None:
    st.divider()
    st.subheader("⚖️ Model vs OCR: who read what?")
    diff = compare_text(tags.visible_text, lines)
    left, right = st.columns(2)
    left.metric("OCR lines the model missed", len(diff["missed_by_model"]))
    left.write(diff["missed_by_model"] or "None. The model read everything OCR found.")
    right.metric("Text only the model reported", len(diff["not_found_by_ocr"]))
    right.write(diff["not_found_by_ocr"] or "None. Everything the model reported is printed on the photo.")
    if diff["not_found_by_ocr"]:
        st.warning("Text the model reported but OCR can't find may be a misreading or an invented line. "
                   "Trust OCR for exact label text.")
