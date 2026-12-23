from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel, Field
from schemas import ExtractionResponse
from extractor import extract_from_text, extract_from_image

app = FastAPI(
    title="StructuraMind API",
    description="Multi-Modal AI Extraction & Structured JSON Engine",
    version="1.0.0",
)


class TextExtractionRequest(BaseModel):
    text: str = Field(..., min_length=3, description="Raw email or voice transcript text")
    input_type_hint: str = Field(default="auto", description="Optional hint: support_email, voice_transcript, or auto")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "StructuraMind"}


@app.post("/extract/text", response_model=ExtractionResponse)
async def extract_text_endpoint(payload: TextExtractionRequest):
    try:
        extracted, usage = await extract_from_text(payload.text, payload.input_type_hint)
        return ExtractionResponse(status="success", extracted_data=extracted, usage=usage)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Extraction or validation failed: {str(e)}")


@app.post("/extract/image", response_model=ExtractionResponse)
async def extract_image_endpoint(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image file (PNG, JPG, WEBP).")

    try:
        image_bytes = await file.read()
        extracted, usage = await extract_from_image(image_bytes)
        return ExtractionResponse(status="success", extracted_data=extracted, usage=usage)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Image extraction failed: {str(e)}")