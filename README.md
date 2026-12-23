# StructuraMind

Multimodal AI extraction engine built with **FastAPI**, **Streamlit**, **Pydantic**, and **`google-genai`** for structured JSON extraction with anti-hallucination controls and run telemetry.

## Key Features
- **Schema-enforced extraction:** Validates outputs against `ExtractedDocument` using Pydantic.
- **Anti-hallucination & auditing:** Uses explicit `null` values for missing data and records gaps in `missing_or_unclear_fields`.
- **Resilience & telemetry:** Includes async retry/backoff on transient `503` errors, model fallback (`gemini-3.5-flash-lite` -> `gemini-3.8-flash` -> `gemini-3.6-flash`), and token/cost/model reporting.

## Repository Contents
- **Code:** `main.py`, `app.py`, `extractor.py`, `schemas.py`, `requirements.txt`
- **Raw Inputs:** `messy-support-email.txt`, `invoice_reciept.jpeg`
- **JSON Outputs:** `extracted_text.json`, `extracted_invoice.json`
- **Verification Screenshots:** `#SHIP-7741JSON.jpeg`, `Metro Coffee Roasters.jpeg`, `uvicorn_window(200 ok).jpeg`

## Verified Runs
1. **Text (`#SHIP-7741` support email):** Classified as `support_email`, kept `document_date`, `currency`, and `total_amount` as `null`, and populated `action_items` + `missing_or_unclear_fields`.
2. **Image (Metro Coffee Roasters receipt):** Classified as `invoice_or_receipt` (`MCR-2026-4812`, `INR`) with line items and totals.
3. **Backend logs:** Confirmed `200 OK` on both `POST /extract/text` and `POST /extract/image`.

## Setup
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# Add GEMINI_API_KEY to a local .env file (not committed)
uvicorn main:app --reload
streamlit run app.py
