import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class PricingCalculateRequest(BaseModel):
    listing_id: uuid.UUID | None = None
    city: str
    district: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    date_from: date
    date_to: date
    apartment_type: str
    rooms: int = Field(ge=1)
    guests: int = Field(ge=1)
    base_price: float = Field(gt=0)
    amenities: list[str] = Field(default_factory=list)


class PricingCalculateResponse(BaseModel):
    listing_id: uuid.UUID
    baseline_price: float
    recommended_price: float
    price_delta_percent: float
    applied_factors: dict[str, float]
    reasoning_factors: dict[str, float | int]
    confidence_score: float
    top_factors: list[str]
    explanation: str
    explanation_payload: dict[str, str | float | int | list[str]]
    llm_applied: bool = False
    llm_delta_percent: float = 0.0
    llm_confidence: float | None = None
    llm_reasoning_factors: list[str] = Field(default_factory=list)
    llm_explanation: str | None = None

    model_config = ConfigDict(from_attributes=True)
