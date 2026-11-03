"""First tests for azure-inventory-api."""
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_products_returns_list():
    response = client.get("/products")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_duplicate_sku_returns_409():
    sku = f"TEST-{uuid.uuid4().hex[:8].upper()}"
    payload = {"name": "Test Widget", "sku": sku, "price": 19.99, "quantity": 5}

    first = client.post("/products", json=payload)
    assert first.status_code == 201

    second = client.post("/products", json=payload)
    assert second.status_code == 409


def test_bad_input_returns_422():
    payload = {"name": "Bad Widget", "sku": "BAD-001", "price": "not-a-price", "quantity": 1}
    response = client.post("/products", json=payload)
    assert response.status_code == 422
