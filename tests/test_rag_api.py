import uuid

from app.schemas.rag import RagContextResponse, RagSearchResponse


def test_rag_endpoints(client, monkeypatch):
    search_payload = RagSearchResponse(
        query="concert near center",
        items=[
            {
                "score": 0.9,
                "event_id": str(uuid.uuid4()),
                "city": "Москва",
                "category": "concert",
                "district": "Central",
                "event_start_at": "2026-06-19T17:00:00",
                "popularity_score": 0.8,
                "geo_lat": 55.75,
                "geo_lon": 37.61,
                "chunk_text": "concert event",
                "source_url": "https://example.com",
            }
        ],
    )
    context_payload = RagContextResponse(
        query="context query",
        context="retrieved context",
        used_event_ids=[str(uuid.uuid4())],
        items=search_payload.items,
    )

    monkeypatch.setattr("app.api.v1.endpoints.rag.RagService.search", lambda self, payload: search_payload)
    monkeypatch.setattr("app.api.v1.endpoints.rag.RagService.build_context", lambda self, payload: context_payload)

    search_response = client.post(
        "/api/v1/rag/search",
        json={"city": "Москва", "query": "concert near center", "date_from": "2026-06-01", "date_to": "2026-06-30", "top_k": 5},
    )
    context_response = client.post(
        "/api/v1/rag/context",
        json={"city": "Москва", "apartment_context": "one-bedroom near downtown", "date": "2026-06-19", "top_k": 3},
    )

    assert search_response.status_code == 200
    assert len(search_response.json()["items"]) == 1
    assert context_response.status_code == 200
    assert context_response.json()["context"] == "retrieved context"
