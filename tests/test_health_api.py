def test_health_endpoints(client):
    root = client.get("/health")
    api = client.get("/api/v1/health")

    assert root.status_code == 200
    assert root.json() == {"status": "ok"}
    assert api.status_code == 200
    assert api.json() == {"status": "ok"}


def test_scheduler_health_endpoint(client):
    response = client.get("/health/scheduler")

    assert response.status_code == 200
    payload = response.json()
    assert {"enabled", "started", "dependency_installed", "jobs"}.issubset(payload.keys())
