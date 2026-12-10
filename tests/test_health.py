"""Health and metadata endpoints."""


def test_root_reports_running(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Inventory API is running"


def test_health_reports_healthy(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_openapi_schema_is_served(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/products" in response.json()["paths"]
