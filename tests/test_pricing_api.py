import uuid


def test_pricing_endpoints(client, monkeypatch):
    listing_id = str(uuid.uuid4())
    pricing_payload = {
        "listing_id": listing_id,
        "baseline_price": 7212.8,
        "recommended_price": 8309.15,
        "price_delta_percent": 66.18,
        "applied_factors": {
            "season_factor": 1.15,
            "weekend_factor": 1.12,
            "district_factor": 1.12,
            "occupancy_factor": 1.0,
            "event_adjustment": 1.152,
            "weather_factor": 1.0,
        },
        "reasoning_factors": {
            "retrieved_events": 7,
            "avg_relevance": 0.33,
            "avg_time_proximity": 0.91,
            "avg_distance_score": 0.5,
            "avg_popularity": 0.77,
        },
        "confidence_score": 0.79,
        "top_factors": ["season_factor", "weekend_factor", "district_factor", "event_adjustment"],
        "explanation": "Hybrid pricing explanation.",
        "explanation_payload": {
            "pricing_mode": "hybrid_baseline_rag_weather_llm",
            "baseline_price": 7212.8,
            "final_price": 8309.15,
            "event_adjustment": 1.152,
            "weather_adjustment": 1.0,
            "retrieved_events": 7,
            "avg_relevance": 0.33,
            "avg_time_proximity": 0.91,
            "avg_distance_score": 0.5,
            "avg_popularity": 0.77,
            "llm_applied": True,
            "llm_delta_percent": -1.2,
            "llm_confidence": 0.85,
            "llm_reasoning_factors": ["event density"],
            "top_factors": ["season_factor"],
        },
        "llm_applied": True,
        "llm_delta_percent": -1.2,
        "llm_confidence": 0.85,
        "llm_reasoning_factors": ["event density"],
        "llm_explanation": "LLM explanation text.",
    }

    monkeypatch.setattr("app.api.v1.endpoints.pricing.PricingService.calculate", lambda self, payload: pricing_payload)

    body = {
        "listing_id": listing_id,
        "city": "Москва",
        "district": "Central",
        "latitude": 55.7558,
        "longitude": 37.6176,
        "date_from": "2026-06-18",
        "date_to": "2026-06-21",
        "apartment_type": "studio",
        "rooms": 1,
        "guests": 2,
        "base_price": 5000,
        "amenities": ["wifi", "kitchen"],
    }

    calculate_response = client.post("/api/v1/pricing/calculate", json=body)
    recommend_response = client.post("/api/v1/pricing/recommend", json=body)

    assert calculate_response.status_code == 200
    assert calculate_response.json()["llm_applied"] is True
    assert calculate_response.json()["recommended_price"] == 8309.15
    assert recommend_response.status_code == 200
    assert recommend_response.json()["llm_explanation"] == "LLM explanation text."


def test_pricing_validation_error(client):
    response = client.post(
        "/api/v1/pricing/calculate",
        json={
            "city": "Москва",
            "district": "Central",
            "latitude": 55.7558,
            "longitude": 37.6176,
            "date_from": "2026-06-18",
            "date_to": "2026-06-21",
            "apartment_type": "studio",
            "rooms": 1,
            "guests": 2,
            "base_price": 0,
            "amenities": ["wifi", "kitchen"],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "base_price"]
