from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(..., description="Name or description of the item or service")
    quantity: float = Field(default=1.0, description="Quantity ordered or billed")
    unit_price: Optional[float] = Field(default=None, description="Price per single unit if stated")
    amount: float = Field(..., description="Total line amount")


class ExtractedDocument(BaseModel):
    reasoning_steps: List[str] = Field(
        ...,
        description="Step-by-step Chain-of-Thought reasoning explaining how fields were identified before filling them."
    )
    input_category: Literal["support_email", "voice_transcript", "invoice_or_receipt", "other"] = Field(
        ...,
        description="Detected category of the input."
    )
    sender_or_vendor: Optional[str] = Field(
        default=None,
        description="Name of the customer, speaker, or business/vendor."
    )
    contact_email_or_phone: Optional[str] = Field(
        default=None,
        description="Email address or phone number if explicitly present."
    )
    document_date: Optional[str] = Field(
        default=None,
        description="Date mentioned in YYYY-MM-DD format if possible, otherwise raw date string."
    )
    reference_id: Optional[str] = Field(
        default=None,
        description="Invoice number, ticket ID, or order number if present."
    )
    currency: Optional[str] = Field(
        default=None,
        description="3-letter currency code like INR, USD, EUR if monetary amounts exist."
    )
    line_items: List[LineItem] = Field(
        default_factory=list,
        description="List of billed items if this is an invoice or receipt; empty list otherwise."
    )
    total_amount: Optional[float] = Field(
        default=None,
        description="Final total monetary amount if present."
    )
    priority_or_urgency: Literal["low", "medium", "high", "not_applicable"] = Field(
        default="not_applicable",
        description="Urgency level for support emails or call transcripts."
    )
    action_items: List[str] = Field(
        default_factory=list,
        description="Clear next steps or requests extracted from the input."
    )
    missing_or_unclear_fields: List[str] = Field(
        default_factory=list,
        description="List any expected fields that were missing or illegible instead of guessing."
    )


class TokenCostMetadata(BaseModel):
    model_used: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float


class ExtractionResponse(BaseModel):
    status: str
    extracted_data: ExtractedDocument
    usage: TokenCostMetadata