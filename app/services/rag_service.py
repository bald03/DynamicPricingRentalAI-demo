from datetime import datetime, time

from app.integrations.qdrant_event_indexer import QdrantEventIndexer
from app.schemas.rag import (
    RagContextRequest,
    RagContextResponse,
    RagSearchItem,
    RagSearchRequest,
    RagSearchResponse,
)


class RagService:
    def __init__(self) -> None:
        self.indexer = QdrantEventIndexer()

    def search(self, payload: RagSearchRequest) -> RagSearchResponse:
        raw = self.indexer.semantic_search(
            query=payload.query,
            city=payload.city,
            date_from=(datetime.combine(payload.date_from, time.min) if payload.date_from else None),
            date_to=(datetime.combine(payload.date_to, time.max) if payload.date_to else None),
            category=payload.category,
            limit=payload.top_k,
            latitude=payload.latitude,
            longitude=payload.longitude,
            radius_km=payload.radius_km,
        )
        items = [self._to_item(point) for point in raw]
        return RagSearchResponse(query=payload.query, items=items)

    def build_context(self, payload: RagContextRequest) -> RagContextResponse:
        query = (
            f"events affecting apartment demand near center in {payload.city} "
            f"on {payload.date.isoformat()} for tourists. {payload.apartment_context}"
        )
        search_result = self.search(
            RagSearchRequest(
                city=payload.city,
                query=query,
                date_from=payload.date,
                date_to=payload.date,
                category=payload.category,
                latitude=payload.latitude,
                longitude=payload.longitude,
                radius_km=payload.radius_km,
                top_k=payload.top_k,
            )
        )

        context_parts = []
        used_event_ids = []
        for item in search_result.items:
            if item.event_id:
                used_event_ids.append(item.event_id)
            line = (
                f"[score={item.score:.3f}] city={item.city} category={item.category} "
                f"date={item.event_start_at} popularity={item.popularity_score} text={item.chunk_text}"
            )
            context_parts.append(line)

        context = "\n".join(context_parts)
        return RagContextResponse(
            query=query,
            context=context,
            used_event_ids=list(dict.fromkeys(used_event_ids)),
            items=search_result.items,
        )

    @staticmethod
    def _to_item(point: dict) -> RagSearchItem:
        payload = point.get("payload") or {}
        return RagSearchItem(
            score=float(point.get("score", 0.0)),
            event_id=payload.get("event_id"),
            city=payload.get("city"),
            category=payload.get("category"),
            district=payload.get("district"),
            event_start_at=payload.get("event_start_at"),
            popularity_score=payload.get("popularity_score"),
            geo_lat=(payload.get("geo") or {}).get("lat") if isinstance(payload.get("geo"), dict) else None,
            geo_lon=(payload.get("geo") or {}).get("lon") if isinstance(payload.get("geo"), dict) else None,
            chunk_text=payload.get("chunk_text", ""),
            source_url=payload.get("source_url"),
        )
