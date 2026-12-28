"""Part 5.2 adversarial tests for the catalog service."""


def test_oversized_restaurant_id_is_422_not_500(client):
    response = client.get("/restaurants/99999999999999999999999999999/menu")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_negative_restaurant_id_is_422(client):
    response = client.get("/restaurants/-1/menu")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_sql_injection_style_restaurant_id_is_rejected(client):
    response = client.get("/restaurants/1%20OR%201=1/menu")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unknown_restaurant_id_still_404_with_error_format(client):
    response = client.get("/restaurants/424242/menu")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "RESTAURANT_NOT_FOUND", "message": "Restaurant not found."}
    }
