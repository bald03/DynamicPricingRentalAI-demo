import uuid


def test_create_and_get_listing(client, monkeypatch):
    listing_id = str(uuid.uuid4())
    listing_payload = {
        "id": listing_id,
        "city": "Москва",
        "district": "Central",
        "latitude": 55.7558,
        "longitude": 37.6176,
        "apartment_type": "studio",
        "rooms": 1,
        "guests": 2,
        "base_price": 5000,
        "amenities": ["wifi", "kitchen"],
        "created_at": "2026-06-12T12:00:00",
    }

    monkeypatch.setattr("app.api.v1.endpoints.listings.ListingService.create", lambda self, payload: listing_payload)
    monkeypatch.setattr(
        "app.api.v1.endpoints.listings.ListingService.get_by_id",
        lambda self, listing_id_value: listing_payload,
    )

    create_response = client.post(
        "/api/v1/listings",
        json={
            "city": "Москва",
            "district": "Central",
            "latitude": 55.7558,
            "longitude": 37.6176,
            "apartment_type": "studio",
            "rooms": 1,
            "guests": 2,
            "base_price": 5000,
            "amenities": ["wifi", "kitchen"],
        },
    )
    get_response = client.get(f"/api/v1/listings/{listing_id}")

    assert create_response.status_code == 200
    assert create_response.json()["id"] == listing_id
    assert get_response.status_code == 200
    assert get_response.json()["city"] == "Москва"
