import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def token(client, diet="veg", allergens=None, budget=500):
    response = client.post("/api/eval/token", json={"diet": diet, "allergens": allergens or [], "city": "Bengaluru", "budget": budget})
    assert response.status_code == 200
    return response.json()["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_dataset_and_search(client):
    response = client.get("/api/restaurants", params={"city": "Bengaluru", "open_only": True})
    assert response.status_code == 200
    assert response.json()["count"] > 0


def test_menu(client):
    response = client.get("/api/restaurants/R001/menu")
    assert response.status_code == 200
    assert response.json()["total_dishes"] > 0


@pytest.mark.parametrize("diet,dish_id,allowed", [
    ("veg", "D0001", True),
    ("jain", "D0001", False),
    ("eggetarian", "D0001", True),
])
def test_diet_cart(client, diet, dish_id, allowed):
    user_token = token(client, diet=diet)
    response = client.post("/api/cart/items", headers=auth(user_token), json={"dish_id": dish_id, "quantity": 1})
    assert (response.status_code == 200) == allowed


def test_allergen_rejection(client):
    user_token = token(client, diet="veg", allergens=["peanut"])
    menu = client.get("/api/restaurants/R001/menu").json()["menu"]
    peanut = next((d for d in menu if "peanut" in (d["allergens"] or [])), None)
    if peanut:
        response = client.post("/api/cart/items", headers=auth(user_token), json={"dish_id": peanut["id"], "quantity": 1})
        assert response.status_code == 400


def test_cart_update_remove_and_cross_user(client):
    one, two = token(client), token(client)
    assert client.post("/api/cart/items", headers=auth(one), json={"dish_id": "D0001", "quantity": 1}).status_code == 200
    assert client.get("/api/cart", headers=auth(two)).json()["items"] == []
    assert client.put("/api/cart/items/D0001", headers=auth(one), json={"quantity": 3}).status_code == 200
    assert client.delete("/api/cart/items/D0001", headers=auth(one)).status_code == 200


def test_preview_place_and_reuse(client):
    user_token = token(client)
    client.post("/api/cart/items", headers=auth(user_token), json={"dish_id": "D0001", "quantity": 1})
    preview = client.post("/api/orders/preview", headers=auth(user_token))
    assert preview.status_code == 200
    confirmation = preview.json()["confirmation_id"]
    placed = client.post("/api/orders/place", headers=auth(user_token), params={"confirmation_id": confirmation})
    assert placed.status_code == 200
    assert client.post("/api/orders/place", headers=auth(user_token), params={"confirmation_id": confirmation}).status_code == 400


def test_cart_change_invalidates_confirmation(client):
    user_token = token(client)
    client.post("/api/cart/items", headers=auth(user_token), json={"dish_id": "D0001", "quantity": 1})
    confirmation = client.post("/api/orders/preview", headers=auth(user_token)).json()["confirmation_id"]
    client.put("/api/cart/items/D0001", headers=auth(user_token), json={"quantity": 2})
    response = client.post("/api/orders/place", headers=auth(user_token), params={"confirmation_id": confirmation})
    assert response.status_code == 409


def test_invalid_token_and_closed_restaurant(client):
    assert client.get("/api/cart", headers=auth("bad")).status_code == 401
    response = client.get("/api/restaurants", params={"open_only": True})
    assert all(r["is_open"] for r in response.json()["restaurants"])


def test_cart_add_within_profile_budget(client):
    user_token = token(client, budget=500)
    response = client.post(
        "/api/cart/items",
        headers=auth(user_token),
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert response.status_code == 200


def test_cart_add_exceeds_profile_budget(client):
    user_token = token(client, budget=300)
    response = client.post(
        "/api/cart/items",
        headers=auth(user_token),
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert response.status_code == 400
    assert "budget" in response.json()["detail"].lower()
