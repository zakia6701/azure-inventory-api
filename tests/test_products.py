"""Product endpoints: create, read, update, delete, and the error cases."""

import pytest


def test_list_is_empty_on_a_fresh_database(client):
    response = client.get("/products")
    assert response.status_code == 200
    assert response.json() == []


def test_create_returns_201_and_the_stored_product(client, product):
    response = client.post("/products", json=product)
    assert response.status_code == 201

    body = response.json()
    assert body["id"] > 0
    assert body["sku"] == product["sku"]
    assert body["price"] == product["price"]


def test_created_product_appears_in_the_list(client, product):
    client.post("/products", json=product)
    response = client.get("/products")
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_by_id_returns_the_product(client, product):
    created = client.post("/products", json=product).json()
    response = client.get(f"/products/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_id_returns_404(client):
    response = client.get("/products/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


def test_duplicate_sku_returns_409(client, product):
    assert client.post("/products", json=product).status_code == 201
    assert client.post("/products", json=product).status_code == 409


@pytest.mark.parametrize(
    "field,value",
    [
        ("price", "not-a-price"),
        ("price", -1),
        ("quantity", -5),
        ("quantity", 1.5),
        ("name", ""),
        ("sku", ""),
    ],
)
def test_invalid_input_returns_422(client, product, field, value):
    response = client.post("/products", json={**product, field: value})
    assert response.status_code == 422


def test_missing_required_field_returns_422(client, product):
    del product["sku"]
    response = client.post("/products", json=product)
    assert response.status_code == 422


def test_patch_updates_only_the_given_field(client, product):
    created = client.post("/products", json=product).json()
    response = client.patch(f"/products/{created['id']}", json={"quantity": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["quantity"] == 3
    assert body["name"] == product["name"]
    assert body["price"] == product["price"]


def test_patch_unknown_id_returns_404(client):
    response = client.patch("/products/9999", json={"quantity": 1})
    assert response.status_code == 404


def test_patch_with_no_fields_returns_422(client, product):
    created = client.post("/products", json=product).json()
    response = client.patch(f"/products/{created['id']}", json={})
    assert response.status_code == 422


def test_patch_to_an_existing_sku_returns_409(client, product):
    first = client.post("/products", json=product).json()
    client.post("/products", json={**product, "sku": "DOCK-OTHER"})

    response = client.patch(f"/products/{first['id']}", json={"sku": "DOCK-OTHER"})
    assert response.status_code == 409


def test_delete_removes_the_product(client, product):
    created = client.post("/products", json=product).json()

    assert client.delete(f"/products/{created['id']}").status_code == 204
    assert client.get(f"/products/{created['id']}").status_code == 404


def test_delete_unknown_id_returns_404(client):
    assert client.delete("/products/9999").status_code == 404


def test_data_survives_a_new_connection(client, product):
    """Proves persistence: the row is in SQLite, not in process memory."""
    created = client.post("/products", json=product).json()

    # A second client opens its own connections to the same file.
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as second_client:
        response = second_client.get(f"/products/{created['id']}")

    assert response.status_code == 200
    assert response.json()["sku"] == product["sku"]
