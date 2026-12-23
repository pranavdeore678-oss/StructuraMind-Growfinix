import json
import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="StructuraMind | AI JSON Engine", page_icon="🧠", layout="wide")

st.title("🧠 StructuraMind: Multi-Modal AI Extraction Engine")
st.caption("Convert messy emails, voice transcripts, and photographed invoices into strictly validated JSON.")

tab1, tab2 = st.tabs(["📝 Text (Emails & Transcripts)", "🧾 Image (Invoices & Receipts)"])

with tab1:
    st.subheader("Extract from Unstructured Text")
    hint = st.selectbox("Input Type Hint", ["auto", "support_email", "voice_transcript"])
    sample_text = (
        "Hi support, this is Rahul Sharma (rahul.s@techcorp.in). Our invoice #INV-2026-88 "
        "dated 10 Dec 2026 shows a charge of ₹14,500 instead of the agreed ₹12,000. "
        "Please fix this urgently before Friday!"
    )
    user_text = st.text_area("Paste email or voice transcript here:", value=sample_text, height=160)

    if st.button("Extract JSON from Text", type="primary"):
        if not user_text.strip():
            st.warning("Please enter some text first.")
        else:
            with st.spinner("Running Chain-of-Thought extraction & Pydantic validation..."):
                try:
                    res = requests.post(
                        f"{API_BASE_URL}/extract/text",
                        json={"text": user_text, "input_type_hint": hint},
                        timeout=60,
                    )
                    if res.status_code == 200:
                        data = res.json()
                        usage = data["usage"]
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Model", usage["model_used"])
                        col2.metric("Input Tokens", usage["input_tokens"])
                        col3.metric("Output Tokens", usage["output_tokens"])
                        col4.metric("Est. Cost (USD)", f"${usage['estimated_cost_usd']:.6f}")

                        st.success("Validated JSON Output:")
                        st.json(data["extracted_data"])
                        st.download_button(
                            "Download JSON",
                            data=json.dumps(data["extracted_data"], indent=2),
                            file_name="extracted_text.json",
                            mime="application/json",
                        )
                    else:
                        st.error(f"Error {res.status_code}: {res.text}")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to FastAPI backend. Make sure `uvicorn main:app --reload` is running!")

with tab2:
    st.subheader("Extract from Invoice or Receipt Photo")
    uploaded_file = st.file_uploader("Upload an invoice or receipt image (JPG, PNG, WEBP)", type=["jpg", "jpeg", "png", "webp"])

    if uploaded_file is not None:
        st.image(uploaded_file, caption="Uploaded Document", width=350)
        if st.button("Extract JSON from Image", type="primary"):
            with st.spinner("Analyzing invoice image with Gemini Vision..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    res = requests.post(f"{API_BASE_URL}/extract/image", files=files, timeout=60)
                    if res.status_code == 200:
                        data = res.json()
                        usage = data["usage"]
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Model", usage["model_used"])
                        col2.metric("Input Tokens", usage["input_tokens"])
                        col3.metric("Output Tokens", usage["output_tokens"])
                        col4.metric("Est. Cost (USD)", f"${usage['estimated_cost_usd']:.6f}")

                        st.success("Validated Invoice JSON:")
                        st.json(data["extracted_data"])
                        st.download_button(
                            "Download Invoice JSON",
                            data=json.dumps(data["extracted_data"], indent=2),
                            file_name="extracted_invoice.json",
                            mime="application/json",
                        )
                    else:
                        st.error(f"Error {res.status_code}: {res.text}")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot connect to FastAPI backend. Make sure `uvicorn main:app --reload` is running!")