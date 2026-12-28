import httpx
import pytest

from app.main import app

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
        return httpx.Response(200, json=MENU)

    app.state.catalog_transport = httpx.MockTransport(handler)
    yield calls
    app.state.catalog_transport = None


def headers(user_id: int) -> dict[str, str]:
    return {"X-User-Id": str(user_id)}


def create_order(client, user_id: int, item_id: int = 1, quantity: int = 1) -> dict:
    body = {"restaurant_id": 1, "items": [{"menu_item_id": item_id, "quantity": quantity}]}
    response = client.post("/orders", json=body, headers=headers(user_id))
    assert response.status_code == 201
    return response.json()


def test_list_orders_returns_only_callers_orders_newest_first(client, catalog):
    first = create_order(client, 7, item_id=1, quantity=2)
    second = create_order(client, 7, item_id=2, quantity=1)
    other = create_order(client, 8, item_id=1, quantity=1)

    response = client.get("/orders", headers=headers(7))
    assert response.status_code == 200
    orders = response.json()
    assert [order["id"] for order in orders] == [second["id"], first["id"]]
    assert all(order["user_id"] == 7 for order in orders)
    assert orders[0]["total_centimes"] == 300
    assert orders[1]["total_centimes"] == 1700
    assert other["id"] not in [order["id"] for order in orders]
    assert set(orders[0]) == {
        "id",
        "user_id",
        "restaurant_id",
        "status",
        "total_centimes",
        "created_at",
        "items",
    }


def test_list_orders_is_empty_for_new_user(client, catalog):
    create_order(client, 7)
    response = client.get("/orders", headers=headers(9))
    assert response.status_code == 200
    assert response.json() == []


def test_get_order_returns_status_and_items(client, catalog):
    created = create_order(client, 7, item_id=1, quantity=3)
    response = client.get(f"/orders/{created['id']}", headers=headers(7))
    assert response.status_code == 200
    body = response.json()
    assert body == created
    assert body["status"] == "CREATED"
    assert body["items"][0]["line_total_centimes"] == 2550


def test_get_other_users_order_is_404(client, catalog):
    created = create_order(client, 7)
    response = client.get(f"/orders/{created['id']}", headers=headers(8))
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "ORDER_NOT_FOUND", "message": "Order not found."}}


def test_get_unknown_order_is_404(client, catalog):
    response = client.get("/orders/999", headers=headers(7))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


def test_non_integer_order_id_is_validation_error(client, catalog):
    response = client.get("/orders/abc", headers=headers(7))
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_history_requires_user_header(client, catalog):
    for path in ("/orders", "/orders/1"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"
        response = client.get(path, headers={"X-User-Id": "not-a-number"})
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_order_history_uses_snapshot_and_does_not_call_catalog(client, catalog):
    created = create_order(client, 7, item_id=1, quantity=1)
    calls_after_create = len(catalog)
    assert calls_after_create == 1

    assert client.get("/orders", headers=headers(7)).status_code == 200
    assert client.get(f"/orders/{created['id']}", headers=headers(7)).status_code == 200
    assert len(catalog) == calls_after_create
