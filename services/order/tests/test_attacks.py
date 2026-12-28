"""Part 5.2 adversarial tests: ways a malicious client could get food for free or crash order."""

import httpx
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.main import app
from app.models import Order

MENU = [
    {"id": 1, "name": "Classic Burger", "price_centimes": 850, "available": True},
    {"id": 2, "name": "Fries", "price_centimes": 300, "available": True},
    {"id": 3, "name": "Caesar Salad", "price_centimes": 650, "available": False},
]


@pytest.fixture()
def catalog():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=MENU)

    app.state.catalog_transport = httpx.MockTransport(handler)
    yield
    app.state.catalog_transport = None


def headers() -> dict[str, str]:
    return {"X-User-Id": "7"}


def count_orders() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Order))


def test_duplicate_lines_cannot_exceed_max_quantity(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 50}] * 50}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert count_orders() == 0


def test_duplicate_lines_are_merged_into_one_line(client, catalog):
    body = {
        "restaurant_id": 1,
        "items": [
            {"menu_item_id": 1, "quantity": 20},
            {"menu_item_id": 2, "quantity": 1},
            {"menu_item_id": 1, "quantity": 30},
        ],
    }
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 201
    order = response.json()
    burger_lines = [item for item in order["items"] if item["menu_item_id"] == 1]
    assert len(burger_lines) == 1
    assert burger_lines[0]["quantity"] == 50
    assert order["total_centimes"] == 50 * 850 + 300


def test_client_price_fields_cannot_lower_total(client, catalog):
    body = {
        "restaurant_id": 1,
        "total_centimes": 1,
        "items": [
            {
                "menu_item_id": 1,
                "quantity": 1,
                "price_centimes": 1,
                "unit_price_centimes": 1,
                "line_total_centimes": 1,
            }
        ],
    }
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 201
    assert response.json()["total_centimes"] == 850
    assert response.json()["items"][0]["unit_price_centimes"] == 850


def test_oversized_order_id_is_422_not_500(client, catalog):
    response = client.get("/orders/99999999999999999999999999999", headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_negative_order_id_is_422(client, catalog):
    response = client.get("/orders/-1", headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_boolean_quantity_is_rejected(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": True}]}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert count_orders() == 0


def test_huge_string_item_id_is_rejected(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": "9" * 5000, "quantity": 1}]}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert count_orders() == 0
