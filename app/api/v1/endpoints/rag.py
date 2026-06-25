from fastapi import APIRouter

from app.schemas.rag import RagContextRequest, RagContextResponse, RagSearchRequest, RagSearchResponse
from app.services.rag_service import RagService

router = APIRouter()


@router.post("/search", response_model=RagSearchResponse)
def rag_search(payload: RagSearchRequest) -> RagSearchResponse:
    service = RagService()
    return service.search(payload)


@router.post("/context", response_model=RagContextResponse)
def rag_context(payload: RagContextRequest) -> RagContextResponse:
    service = RagService()
    return service.build_context(payload)
