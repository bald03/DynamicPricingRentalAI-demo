from fastapi import APIRouter

from app.api.v1.endpoints import events, health, ingestion, listings, pricing, rag

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(listings.router, prefix="/listings", tags=["listings"])
api_router.include_router(pricing.router, prefix="/pricing", tags=["pricing"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
api_router.include_router(rag.router, prefix="/rag", tags=["rag"])
