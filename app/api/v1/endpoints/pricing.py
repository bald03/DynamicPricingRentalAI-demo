from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.pricing import PricingCalculateRequest, PricingCalculateResponse
from app.services.pricing_service import PricingService

router = APIRouter()


@router.post("/calculate", response_model=PricingCalculateResponse)
def calculate_price(payload: PricingCalculateRequest, db: Session = Depends(get_db)) -> PricingCalculateResponse:
    service = PricingService(db)
    return service.calculate(payload)


@router.post("/recommend", response_model=PricingCalculateResponse)
def recommend_price(payload: PricingCalculateRequest, db: Session = Depends(get_db)) -> PricingCalculateResponse:
    service = PricingService(db)
    return service.calculate(payload)
