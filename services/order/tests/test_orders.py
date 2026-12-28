import httpx
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.main import app
from app.models import Order, OrderItem

MENU = [
    {"id": 1, "name": "Classic Burger", "price_centimes": 850, "available": True},
    {"id": 2, "name": "Fries", "price_centimes": 300, "available": True},
    {"id": 3, "name": "Caesar Salad", "price_centimes": 650, "available": False},
]


@pytest.fixture()
def catalog():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        path = request.url.path
        if path == "/restaurants/999/menu":
            return httpx.Response(
                404,
                json={"error": {"code": "RESTAURANT_NOT_FOUND", "message": "not found"}},
            )
        if path == "/restaurants/500/menu":
            raise httpx.ConnectError("catalog down", request=request)
        if path == "/restaurants/501/menu":
            return httpx.Response(500, json={"error": {"code": "HTTP_ERROR", "message": "boom"}})
        if path == "/restaurants/502/menu":
            return httpx.Response(200, text="<html>not json</html>")
        if path == "/restaurants/503/menu":
            return httpx.Response(200, json={"items": MENU})
        if path == "/restaurants/504/menu":
            bad = [{**MENU[0], "price_centimes": "850"}]
            return httpx.Response(200, json=bad)
        return httpx.Response(200, json=MENU)

    app.state.catalog_transport = httpx.MockTransport(handler)
    yield calls
    app.state.catalog_transport = None


def headers(user_id: int = 7) -> dict[str, str]:
    return {"X-User-Id": str(user_id)}


def order_body(**overrides) -> dict:
    body = {
        "restaurant_id": 1,
        "items": [
            {"menu_item_id": 1, "quantity": 2},
            {"menu_item_id": 2, "quantity": 1},
        ],
    }
    body.update(overrides)
    return body


def count_orders() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Order))


def test_create_order_uses_catalog_prices_and_snapshots_lines(client, catalog):
    response = client.post("/orders", json=order_body(), headers=headers())
    assert response.status_code == 201
    body = response.json()
    assert body["user_id"] == 7
    assert body["restaurant_id"] == 1
    assert body["status"] == "CREATED"
    assert body["total_centimes"] == 2 * 850 + 300
    assert [item["name"] for item in body["items"]] == ["Classic Burger", "Fries"]
    assert body["items"][0] == {
        "menu_item_id": 1,
        "name": "Classic Burger",
        "unit_price_centimes": 850,
        "quantity": 2,
        "line_total_centimes": 1700,
    }
    assert body["items"][1]["line_total_centimes"] == 300
    assert body["created_at"]

    assert len(catalog) == 1
    assert str(catalog[0].url) == "http://catalog:8002/restaurants/1/menu"

    with SessionLocal() as db:
        stored = db.get(Order, body["id"])
        assert stored is not None
        assert stored.total_centimes == 2000
        assert stored.user_id == 7
        lines = db.scalars(select(OrderItem).where(OrderItem.order_id == stored.id)).all()
        assert {(line.menu_item_id, line.unit_price_centimes) for line in lines} == {
            (1, 850),
            (2, 300),
        }


def test_client_supplied_prices_are_ignored(client, catalog):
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
    order = response.json()
    assert order["total_centimes"] == 850
    assert order["items"][0]["unit_price_centimes"] == 850
    assert order["items"][0]["line_total_centimes"] == 850
    with SessionLocal() as db:
        stored = db.get(Order, order["id"])
        assert stored.total_centimes == 850
        line = db.scalars(select(OrderItem).where(OrderItem.order_id == stored.id)).one()
        assert line.unit_price_centimes == 850


def test_duplicate_lines_over_limit_are_rejected(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 50}] * 50}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == (
        "body.items: total quantity for menu item 1 must be at most 50."
    )
    assert catalog == []
    assert count_orders() == 0


def test_duplicate_lines_slightly_over_limit_are_rejected(client, catalog):
    items = [{"menu_item_id": 1, "quantity": 20}, {"menu_item_id": 1, "quantity": 31}]
    response = client.post("/orders", json={"restaurant_id": 1, "items": items}, headers=headers())
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert count_orders() == 0


def test_duplicate_lines_within_limit_are_merged(client, catalog):
    items = [
        {"menu_item_id": 1, "quantity": 20},
        {"menu_item_id": 2, "quantity": 1},
        {"menu_item_id": 1, "quantity": 30},
    ]
    response = client.post("/orders", json={"restaurant_id": 1, "items": items}, headers=headers())
    assert response.status_code == 201
    order = response.json()
    assert len(order["items"]) == 2
    assert [item["menu_item_id"] for item in order["items"]] == [1, 2]
    assert order["items"][0]["quantity"] == 50
    assert order["items"][0]["line_total_centimes"] == 50 * 850
    assert order["total_centimes"] == 50 * 850 + 300
    with SessionLocal() as db:
        stored_lines = db.scalars(select(OrderItem).where(OrderItem.order_id == order["id"])).all()
        assert len(stored_lines) == 2


def test_order_totals_are_exact_integer_centimes(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 50}]}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 201
    assert response.json()["total_centimes"] == 42500


def test_create_order_requires_user_header(client, catalog):
    response = client.post("/orders", json=order_body())
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert catalog == []
    assert count_orders() == 0


@pytest.mark.parametrize("bad_user", ["abc", "0", "-5", "1.5"])
def test_invalid_user_header_is_rejected(client, catalog, bad_user):
    response = client.post("/orders", json=order_body(), headers={"X-User-Id": bad_user})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert catalog == []
    assert count_orders() == 0


def test_unknown_restaurant_is_404(client, catalog):
    response = client.post("/orders", json=order_body(restaurant_id=999), headers=headers())
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"
    assert count_orders() == 0


def test_unknown_menu_item_is_404(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 77, "quantity": 1}]}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MENU_ITEM_NOT_FOUND"
    assert count_orders() == 0


def test_unavailable_item_is_409(client, catalog):
    body = {"restaurant_id": 1, "items": [{"menu_item_id": 3, "quantity": 1}]}
    response = client.post("/orders", json=body, headers=headers())
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ITEM_UNAVAILABLE"
    assert count_orders() == 0


@pytest.mark.parametrize("restaurant_id", [500, 501, 502, 503, 504])
def test_catalog_failures_are_503(client, catalog, restaurant_id):
    response = client.post(
        "/orders", json=order_body(restaurant_id=restaurant_id), headers=headers()
    )
    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "CATALOG_UNAVAILABLE", "message": "Catalog service is unavailable."}
    }
    assert count_orders() == 0


@pytest.mark.parametrize(
    "bad_body",
    [
        {"restaurant_id": 1, "items": []},
        {"restaurant_id": 1},
        {"items": [{"menu_item_id": 1, "quantity": 1}]},
        {"restaurant_id": 0, "items": [{"menu_item_id": 1, "quantity": 1}]},
        {"restaurant_id": "1", "items": [{"menu_item_id": 1, "quantity": 1}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 0}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": -1}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 51}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": "2"}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1.5}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": True}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 0, "quantity": 1}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": -4, "quantity": 1}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": "1", "quantity": 1}]},
        {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}] * 51},
    ],
)
def test_invalid_cart_is_422_with_error_format(client, catalog, bad_body):
    response = client.post("/orders", json=bad_body, headers=headers())
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"]
    assert catalog == []
    assert count_orders() == 0
