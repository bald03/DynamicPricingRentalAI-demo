import uuid


def test_events_endpoints(client, monkeypatch):
    item = {
        "id": str(uuid.uuid4()),
        "source": "kudago",
        "external_id": "123",
        "city": "Москва",
        "title": "концерт",
        "description": "Описание",
        "category": "concert",
        "venue_name": "Hall",
        "district": "Central",
        "popularity_score": 0.88,
        "start_at": "2026-06-19T17:00:00",
        "end_at": "2026-06-19T19:00:00",
        "latitude": 55.75,
        "longitude": 37.61,
        "source_url": "https://example.com",
    }

    monkeypatch.setattr(
        "app.api.v1.endpoints.events.EventService.search",
        lambda self, city, query, limit, start_from=None: {"total": 1, "items": [item]},
    )
    monkeypatch.setattr(
        "app.api.v1.endpoints.events.EventService.list_events",
        lambda self, city, date_from, date_to, category, limit: {"items": [item]},
    )

    search_response = client.get("/api/v1/events/search", params={"city": "Москва", "query": "концерт", "limit": 20})
    list_response = client.get(
        "/api/v1/events",
        params={"city": "Москва", "date_from": "2026-06-01", "date_to": "2026-06-30", "category": "concert"},
    )

    assert search_response.status_code == 200
    assert search_response.json()["total"] == 1
    assert list_response.status_code == 200
    assert len(list_response.json()["items"]) == 1
