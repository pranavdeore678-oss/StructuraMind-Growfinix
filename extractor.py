import asyncio
import os
import random
from io import BytesIO
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from PIL import Image
from schemas import ExtractedDocument, TokenCostMetadata

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_ID = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

FALLBACK_MODELS = [
    MODEL_ID,
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
]

MODEL_PRICING_PER_1M = {
    "gemini-3.5-flash-lite": {"input": 0.30, "output": 2.50},
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
    "gemini-3.6-flash": {"input": 0.30, "output": 2.50},
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50},
    "gemini-2.5-flash-lite": {"input": 0.10, "output": 0.40},
}

SYSTEM_PROMPT = """
You are StructuraMind, an enterprise data-extraction engine.
Your job is to convert messy emails, voice transcripts, and photographed invoices into strictly validated JSON.

STRICT RULES:
1. NEVER hallucinate or guess missing data. If a date, total, or ID is missing or unreadable, set it to null and note it in `missing_or_unclear_fields`.
2. Always fill `reasoning_steps` FIRST using step-by-step Chain-of-Thought analysis before populating the final JSON fields.
3. Convert currencies to standard 3-letter codes (e.g., ₹ or Rs -> INR, $ -> USD, € -> EUR).

FEW-SHOT EXAMPLES:

Example 1 (Messy Support Email):
Input: "hey team!! order #ORD-9921 arrived broken today (12 dec 2026) :( pls send replacement asap!! - Priya (priya@example.com)"
Output Reasoning:
- Identified sender as Priya with email priya@example.com.
- Found order reference #ORD-9921 and date 2026-12-12.
- Customer reports broken item and asks for urgent replacement -> high urgency.
- No monetary total mentioned -> total_amount is null.

Example 2 (Voice Transcript):
Input: "Uh yeah hi this is Marcus calling about my billing, I think I was charged twice on invoice INV-404 for 150 dollars, can someone call me back at 555-0192?"
Output Reasoning:
- Input is a spoken call transcript from Marcus, phone 555-0192.
- Referenced invoice INV-404 and amount 150 USD.
- Action needed: verify duplicate charge and call customer back.
"""


def _get_client() -> genai.Client:
    if not API_KEY or API_KEY == "your_actual_gemini_api_key_here":
        raise ValueError("GEMINI_API_KEY is missing. Please add it to your .env file.")
    return genai.Client(api_key=API_KEY)


def _calculate_usage(response, model_id: str) -> TokenCostMetadata:
    usage = response.usage_metadata
    input_tokens = getattr(usage, "prompt_token_count", 0) or 0
    output_tokens = getattr(usage, "candidates_token_count", 0) or 0
    total_tokens = getattr(usage, "total_token_count", input_tokens + output_tokens) or (input_tokens + output_tokens)

    rates = MODEL_PRICING_PER_1M.get(model_id, {"input": 0.75, "output": 3.75})
    cost = ((input_tokens / 1_000_000) * rates["input"]) + ((output_tokens / 1_000_000) * rates["output"])

    return TokenCostMetadata(
        model_used=model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=round(cost, 6),
    )


def _is_retryable_503(err: Exception) -> bool:
    code = getattr(err, "code", None) or getattr(err, "status_code", None)
    msg = str(err)
    return code == 503 or "503" in msg or "UNAVAILABLE" in msg


async def _generate_with_retry_and_fallback(
    client: genai.Client,
    contents,
    config: types.GenerateContentConfig,
    max_retries_per_model: int = 2,
):
    models = list(dict.fromkeys(m for m in FALLBACK_MODELS if m))
    last_error = None

    async with client.aio as aclient:
        for model_name in models:
            for attempt in range(max_retries_per_model + 1):
                try:
                    response = await aclient.models.generate_content(
                        model=model_name,
                        contents=contents,
                        config=config,
                    )
                    return response, model_name
                except errors.APIError as err:
                    last_error = err
                    if not _is_retryable_503(err):
                        raise
                    if attempt < max_retries_per_model:
                        await asyncio.sleep((2**attempt) + random.uniform(0.1, 0.5))

    raise last_error


async def extract_from_text(raw_text: str, hint_type: str = "auto") -> tuple[ExtractedDocument, TokenCostMetadata]:
    client = _get_client()
    prompt = f"Input Category Hint: {hint_type}\n\nExtract structured data from this input:\n{raw_text}"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=ExtractedDocument,
        temperature=0.1,
    )

    response, used_model = await _generate_with_retry_and_fallback(client, prompt, config)
    if not response.text:
        raise ValueError("Model returned an empty response.")

    parsed_data = ExtractedDocument.model_validate_json(response.text)
    usage_meta = _calculate_usage(response, used_model)
    return parsed_data, usage_meta


async def extract_from_image(image_bytes: bytes) -> tuple[ExtractedDocument, TokenCostMetadata]:
    client = _get_client()
    with Image.open(BytesIO(image_bytes)) as img:
        pil_image = img.convert("RGB")

    prompt = (
        "Analyze this photographed invoice, receipt, or document carefully. "
        "Read all line items, dates, vendor details, currency, and totals, and return strictly validated JSON."
    )
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=ExtractedDocument,
        temperature=0.1,
    )

    try:
        response, used_model = await _generate_with_retry_and_fallback(client, [prompt, pil_image], config)
    finally:
        pil_image.close()

    if not response.text:
        raise ValueError("Model returned an empty response.")

    parsed_data = ExtractedDocument.model_validate_json(response.text)
    usage_meta = _calculate_usage(response, used_model)
    return parsed_data, usage_meta