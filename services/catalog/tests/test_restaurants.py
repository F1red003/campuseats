from sqlalchemy import func, select


def test_list_restaurants_returns_seeded_catalog(client):
    response = client.get("/restaurants")
    assert response.status_code == 200
    body = response.json()
    assert [restaurant["name"] for restaurant in body] == ["Campus Grill", "Pasta Piazza"]
    assert set(body[0]) == {"id", "name", "description"}
    assert body[0]["description"]


def test_menu_returns_items_including_unavailable(client):
    response = client.get("/restaurants/1/menu")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 4
    assert [item["name"] for item in items] == [
        "Classic Burger",
        "Veggie Wrap",
        "Fries",
        "Caesar Salad",
    ]
    assert all(set(item) == {"id", "name", "price_centimes", "available"} for item in items)
    assert all(isinstance(item["price_centimes"], int) for item in items)
    caesar = next(item for item in items if item["name"] == "Caesar Salad")
    assert caesar["available"] is False
    assert all(item["available"] is True for item in items if item is not caesar)


def test_unknown_restaurant_menu_is_404(client):
    response = client.get("/restaurants/999/menu")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "RESTAURANT_NOT_FOUND", "message": "Restaurant not found."}
    }


def test_non_integer_restaurant_id_is_validation_error(client):
    response = client.get("/restaurants/abc/menu")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_seed_is_idempotent(client):
    from app.db import SessionLocal
    from app.models import Restaurant
    from app.seed import seed_catalog

    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(Restaurant))
        seed_catalog(db)
        after = db.scalar(select(func.count()).select_from(Restaurant))
    assert before == after == 2


def test_menu_with_100_items_returns_all(client):
    from app.db import SessionLocal
    from app.models import MenuItem, Restaurant

    with SessionLocal() as db:
        restaurant = Restaurant(name="Big Menu", description="100 items")
        restaurant.items = [
            MenuItem(name=f"Item {i}", price_centimes=100 + i, available=True) for i in range(100)
        ]
        db.add(restaurant)
        db.commit()
        restaurant_id = restaurant.id

    response = client.get(f"/restaurants/{restaurant_id}/menu")
    assert response.status_code == 200
    assert len(response.json()) == 100
