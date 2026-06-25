import uuid


def test_ingestion_endpoints(client, monkeypatch):
    response_payload = {"job_id": str(uuid.uuid4()), "status": "success", "processed_count": 10}

    monkeypatch.setattr("app.api.v1.endpoints.ingestion.IngestionService.ingest_events", lambda self, payload: response_payload)
    monkeypatch.setattr("app.api.v1.endpoints.ingestion.IngestionService.ingest_weather", lambda self, payload: response_payload)
    monkeypatch.setattr("app.api.v1.endpoints.ingestion.IngestionService.ingest_seed_events", lambda self, payload: response_payload)
    monkeypatch.setattr("app.api.v1.endpoints.ingestion.IngestionService.reindex_events", lambda self, payload: response_payload)

    events = client.post(
        "/api/v1/ingestion/events",
        json={"location": "msk", "page_size": 10, "max_pages": 1, "actual_since": "2026-06-01", "categories": ["concert"]},
    )
    weather = client.post(
        "/api/v1/ingestion/weather",
        json={
            "city": "Москва",
            "latitude": 55.7558,
            "longitude": 37.6176,
            "date_from": "2026-06-13",
            "date_to": "2026-06-15",
        },
    )
    seed = client.post(
        "/api/v1/ingestion/events/seed",
        json={"city": "Москва", "district": "Central", "start_date": "2026-06-01", "days": 30, "items_count": 25},
    )
    reindex = client.post(
        "/api/v1/ingestion/events/reindex",
        json={"city": "Москва", "start_date": "2026-06-01", "limit": 100},
    )

    for response in (events, weather, seed, reindex):
        assert response.status_code == 200
        assert response.json()["status"] == "success"
