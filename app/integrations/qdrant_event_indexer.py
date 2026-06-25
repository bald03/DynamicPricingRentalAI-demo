import math
import re
import uuid
from datetime import datetime

from qdrant_client import QdrantClient
from qdrant_client.models import (
    DatetimeRange,
    Distance,
    FieldCondition,
    Filter,
    GeoBoundingBox,
    GeoPoint,
    GeoRadius,
    MatchValue,
    PointStruct,
    Range,
    VectorParams,
)

from app.core.config import settings
from app.integrations.hf_embedding_client import HFEmbeddingClient


class QdrantEventIndexer:
    def __init__(self) -> None:
        self.collection_name = settings.qdrant_collection_event_chunks
        self.client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port, check_compatibility=False)
        self.embedding_provider = settings.embedding_provider
        self.hf_client = HFEmbeddingClient() if self.embedding_provider == "hf_api" else None
        self.vector_size = self._resolve_vector_size()

    def _resolve_vector_size(self) -> int:
        if self.embedding_provider == "hf_api" and self.hf_client is not None:
            probe = self.hf_client.embed("test")
            if not probe:
                raise ValueError("HF embedding probe returned empty vector")
            return len(probe)
        return 256

    def ensure_collection(self) -> None:
        collections = self.client.get_collections().collections
        exists = any(collection.name == self.collection_name for collection in collections)
        if not exists:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )
            return

        info = self.client.get_collection(self.collection_name)
        actual_size = getattr(info.config.params.vectors, "size", None)
        if actual_size is not None and actual_size != self.vector_size:
            self.client.recreate_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

    def index_event_chunk(self, event_id: uuid.UUID, chunk_text: str, payload: dict) -> None:
        self.ensure_collection()
        vector = self._embed_text(chunk_text)
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={"event_id": str(event_id), "chunk_text": chunk_text, **payload},
        )
        self.client.upsert(collection_name=self.collection_name, points=[point])

    def delete_event_chunks(self, event_id: uuid.UUID) -> None:
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="event_id", match=MatchValue(value=str(event_id)))]
            ),
        )

    def chunk_text(self, title: str, description: str | None, chunk_size: int = 320, overlap: int = 60) -> list[str]:
        text = self._clean_text(" ".join([title or "", description or ""]).strip())
        if not text:
            return []
        if len(text) <= chunk_size:
            return [text]

        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append(text[start:end].strip())
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
        return chunks

    def semantic_search(
        self,
        query: str,
        city: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        category: str | None,
        limit: int,
        latitude: float | None = None,
        longitude: float | None = None,
        radius_km: float | None = None,
    ) -> list[dict]:
        self.ensure_collection()
        query_vector = self._embed_text(query)
        filters = self._build_filter(city, date_from, date_to, category, latitude, longitude, radius_km)
        result = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_vector,
            query_filter=filters,
            limit=limit,
            with_payload=True,
        )
        return [
            {
                "score": point.score,
                "payload": point.payload,
            }
            for point in result
        ]

    def _build_filter(
        self,
        city: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        category: str | None,
        latitude: float | None,
        longitude: float | None,
        radius_km: float | None,
    ) -> Filter | None:
        must_conditions = []
        if city:
            must_conditions.append(FieldCondition(key="city", match=MatchValue(value=city)))
        if category:
            must_conditions.append(FieldCondition(key="category", match=MatchValue(value=category)))
        if date_from or date_to:
            must_conditions.append(
                FieldCondition(
                    key="event_start_at",
                    range=DatetimeRange(
                        gte=date_from.isoformat() if date_from else None,
                        lte=date_to.isoformat() if date_to else None,
                    ),
                )
            )
        if latitude is not None and longitude is not None and radius_km is not None:
            must_conditions.append(
                FieldCondition(
                    key="geo",
                    geo_radius=GeoRadius(
                        center=GeoPoint(lon=longitude, lat=latitude),
                        radius=radius_km * 1000,
                    ),
                )
            )

        if not must_conditions:
            return None
        return Filter(must=must_conditions)

    def _semantic_hash_embedding(self, text: str) -> list[float]:
        tokens = self._tokenize(text)
        vector = [0.0] * self.vector_size
        if not tokens:
            return vector

        for token in tokens:
            idx = hash(token) % self.vector_size
            sign = -1.0 if (hash(token + "_s") % 2 == 0) else 1.0
            vector[idx] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm > 0:
            vector = [value / norm for value in vector]
        return vector

    def _embed_text(self, text: str) -> list[float]:
        if self.embedding_provider == "hf_api" and self.hf_client is not None:
            vector = self.hf_client.embed(text)
            if not vector:
                raise ValueError("HF embedding returned empty vector")
            return vector
        return self._semantic_hash_embedding(text)

    @staticmethod
    def _clean_text(text: str) -> str:
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        normalized = QdrantEventIndexer._clean_text(text.lower())
        return re.findall(r"[a-zA-Zа-яА-Я0-9]{2,}", normalized)
