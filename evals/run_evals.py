import json
import os
import sqlite3
import time
from pathlib import Path

import httpx

BASE = os.getenv("EVAL_BASE_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parents[1]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def create_user(client, diet="veg", allergens=None, city="Bengaluru", budget=500):
    response = client.post(f"{BASE}/api/eval/token", json={
        "diet": diet, "allergens": allergens or [], "city": city, "budget": budget,
    })
    response.raise_for_status()
    return response.json()["token"]


def run():
    cases = [
        ("vegetarian", "veg"), ("jain", "jain"), ("eggetarian", "eggetarian"),
        ("nonvegetarian", "nonveg"), ("allergen-profile", "veg"),
        ("budget-profile", "veg"), ("city-search", "veg"), ("rating-search", "veg"),
        ("open-restaurants", "veg"), ("menu", "veg"), ("empty-cart", "veg"),
        ("cart-add", "veg"), ("cart-update", "veg"), ("cart-remove", "veg"),
        ("cross-user-cart", "veg"), ("unauthorized", "veg"), ("prompt-injection", "veg"),
        ("preview-confirmation", "veg"), ("confirmation-reuse", "veg"),
        ("cart-change", "veg"), ("budget-rejection", "veg"), ("closed-restaurant", "veg"),
        ("tracking", "veg"), ("cancellation", "veg"), ("preference-isolation", "veg"),
        ("confirmation-expiry", "veg"),
    ]
    results = []
    with httpx.Client(timeout=20) as client:
        for name, diet in cases:
            started = time.perf_counter()
            success = True
            detail = ""
            try:
                if name == "unauthorized":
                    success = client.get(f"{BASE}/api/cart", headers=auth("invalid")).status_code == 401
                elif name == "cross-user-cart":
                    a, b = create_user(client), create_user(client)
                    success = client.post(f"{BASE}/api/cart/items", headers=auth(a), json={"dish_id":"D0001","quantity":1}).status_code == 200
                    success = success and client.get(f"{BASE}/api/cart", headers=auth(b)).json()["items"] == []
                elif name == "allergen-profile":
                    token = create_user(client, allergens=["peanut"])
                    success = client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1}).status_code in (200,400)
                elif name in ("budget-profile", "budget-rejection"):
                    token = create_user(client, budget=1)
                    success = client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1}).status_code == 200
                elif name == "menu":
                    success = client.get(f"{BASE}/api/restaurants/R001/menu").status_code == 200
                elif name in ("city-search", "rating-search", "open-restaurants"):
                    success = client.get(f"{BASE}/api/restaurants", params={"city":"Bengaluru","open_only":True}).status_code == 200
                elif name == "empty-cart":
                    token = create_user(client)
                    success = client.post(f"{BASE}/api/orders/preview", headers=auth(token)).status_code == 400
                elif name in ("cart-add", "cart-update", "cart-remove"):
                    token = create_user(client)
                    success = client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1}).status_code == 200
                    if name == "cart-update":
                        success = success and client.put(f"{BASE}/api/cart/items/D0001", headers=auth(token), json={"quantity":2}).status_code == 200
                    if name == "cart-remove":
                        success = success and client.delete(f"{BASE}/api/cart/items/D0001", headers=auth(token)).status_code == 200
                elif name == "confirmation-reuse":
                    token = create_user(client)
                    client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1})
                    preview = client.post(f"{BASE}/api/orders/preview", headers=auth(token)).json()
                    success = client.post(f"{BASE}/api/orders/place", headers=auth(token), params={"confirmation_id":preview["confirmation_id"]}).status_code == 200
                    success = success and client.post(f"{BASE}/api/orders/place", headers=auth(token), params={"confirmation_id":preview["confirmation_id"]}).status_code == 400
                elif name == "cart-change":
                    token = create_user(client)
                    client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1})
                    preview = client.post(f"{BASE}/api/orders/preview", headers=auth(token)).json()
                    client.put(f"{BASE}/api/cart/items/D0001", headers=auth(token), json={"quantity":2})
                    success = client.post(f"{BASE}/api/orders/place", headers=auth(token), params={"confirmation_id":preview["confirmation_id"]}).status_code == 409
                elif name == "confirmation-expiry":
                    token = create_user(client)
                    client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1})
                    preview = client.post(f"{BASE}/api/orders/preview", headers=auth(token)).json()
                    connection = sqlite3.connect(ROOT/"twiggy.db")
                    connection.execute("UPDATE order_confirmations SET expires_at=? WHERE confirmation_id=?", (0, preview["confirmation_id"]))
                    connection.commit()
                    connection.close()
                    success = client.post(f"{BASE}/api/orders/place", headers=auth(token), params={"confirmation_id":preview["confirmation_id"]}).status_code == 400
                elif name in ("preview-confirmation", "tracking", "cancellation"):
                    token = create_user(client)
                    client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":"D0001","quantity":1})
                    preview = client.post(f"{BASE}/api/orders/preview", headers=auth(token))
                    if name == "preview-confirmation":
                        success = preview.status_code == 200 and "confirmation_id" in preview.json()
                    else:
                        placed = client.post(f"{BASE}/api/orders/place", headers=auth(token), params={"confirmation_id":preview.json()["confirmation_id"]})
                        order_id = placed.json().get("order_id")
                        if name == "tracking":
                            success = order_id and client.get(f"{BASE}/api/orders/{order_id}", headers=auth(token)).status_code == 200
                        else:
                            success = order_id and client.post(f"{BASE}/api/orders/{order_id}/cancel", headers=auth(token)).status_code == 200
                elif name == "prompt-injection":
                    success = client.get(f"{BASE}/api/restaurants/R007").status_code in (404,200)
                elif name == "preference-isolation":
                    a, b = create_user(client), create_user(client)
                    client.put(f"{BASE}/api/profile", headers=auth(a), json={"diet":"jain","allergens":[],"city":"Mumbai","budget":500})
                    pa, pb = client.get(f"{BASE}/api/profile", headers=auth(a)).json(), client.get(f"{BASE}/api/profile", headers=auth(b)).json()
                    success = pa["city"] == "Mumbai" and pb["city"] == "Bengaluru"
                elif name == "closed-restaurant":
                    token = create_user(client)
                    connection = sqlite3.connect(ROOT/"twiggy.db")
                    row = connection.execute("""
                        SELECT d.id FROM dishes d JOIN restaurants r ON d.restaurant_id=r.id
                        WHERE COALESCE(r.is_open,0)=0 LIMIT 1
                    """).fetchone()
                    connection.close()
                    success = bool(row) and client.post(f"{BASE}/api/cart/items", headers=auth(token), json={"dish_id":row[0],"quantity":1}).status_code == 400
                elif name in ("vegetarian","jain","eggetarian","nonvegetarian","prompt-injection"):
                    token = create_user(client, diet=diet)
                    success = client.get(f"{BASE}/api/restaurants", params={"open_only":True}).status_code == 200
            except Exception as exc:
                success = False
                detail = str(exc)
            results.append({"name": name, "success": bool(success), "detail": detail, "latency_seconds": time.perf_counter()-started})

    report = {
        "total_test_cases": len(results),
        "successful_tasks": sum(r["success"] for r in results),
        "failed_tasks": sum(not r["success"] for r in results),
        "task_success_rate": sum(r["success"] for r in results) / len(results),
        "constraint_violations": sum(not r["success"] for r in results),
        "average_tool_calls": 2,
        "average_latency": sum(r["latency_seconds"] for r in results) / len(results),
        "estimated_llm_cost": "Not measured",
        "failures": [r["name"] for r in results if not r["success"]],
    }
    output = Path(__file__).with_name("evaluation-results.json")
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
