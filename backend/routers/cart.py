import json
import re
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from backend.database import get_connection

router = APIRouter()
security = HTTPBearer()


class CartItem(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)


class QuantityUpdate(BaseModel):
    quantity: int = Field(ge=1, le=50)


def get_authenticated_user(credentials: HTTPAuthorizationCredentials):
    connection = get_connection()
    user = connection.execute("SELECT * FROM users WHERE token = ?", (credentials.credentials,)).fetchone()
    connection.close()
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")
    return user


def parse_allergens(value):
    if not value:
        return set()
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return {str(a).strip().lower() for a in parsed}
    except (json.JSONDecodeError, TypeError):
        pass
    return {a.strip().lower() for a in re.split(r"[;,]", str(value)) if a.strip()}


def validate_dish(dish, restaurant, user):
    if not restaurant or not restaurant["is_open"]:
        raise HTTPException(status_code=400, detail="Restaurant is closed")
    diet = user["diet"].lower()
    veg_type = (dish["veg_type"] or "").lower()
    if diet == "veg" and veg_type != "veg":
        raise HTTPException(status_code=400, detail="Only vegetarian dishes allowed")
    if diet == "jain" and (veg_type != "veg" or not dish["jain_friendly"]):
        raise HTTPException(status_code=400, detail="Dish is not Jain-friendly")
    if diet == "eggetarian" and veg_type not in ("veg", "egg"):
        raise HTTPException(status_code=400, detail="Non-vegetarian dishes are not allowed")
    dish_allergens = parse_allergens(dish["allergens"])
    user_allergens = {a.strip().lower() for a in (user["allergens"] or "").split(",") if a.strip()}
    if dish_allergens & user_allergens:
        raise HTTPException(status_code=400, detail="Dish contains an allergen from your profile")


@router.post("/cart/items")
def add_to_cart(item: CartItem, credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    dish = connection.execute("SELECT * FROM dishes WHERE id = ?", (item.dish_id,)).fetchone()
    if dish is None:
        connection.close()
        raise HTTPException(status_code=404, detail="Dish not found")
    restaurant = connection.execute("SELECT * FROM restaurants WHERE id = ?", (dish["restaurant_id"],)).fetchone()
    try:
        validate_dish(dish, restaurant, user)
    except HTTPException:
        connection.close()
        raise
    existing = connection.execute(
        "SELECT quantity FROM cart_items WHERE user_id = ? AND dish_id = ?", (user["id"], item.dish_id)
    ).fetchone()
    quantity = item.quantity if existing is None else existing["quantity"] + item.quantity
    if quantity > 50:
        connection.close()
        raise HTTPException(status_code=400, detail="Maximum quantity per dish is 50")
    current_total = connection.execute("""
        SELECT COALESCE(SUM(d.price * c.quantity), 0)
        FROM cart_items c JOIN dishes d ON d.id = c.dish_id
        WHERE c.user_id = ?
    """, (user["id"],)).fetchone()[0]
    projected_total = round(float(current_total) + float(dish["price"]) * item.quantity, 2)
    if projected_total > float(user["budget"]):
        connection.close()
        raise HTTPException(
            status_code=400,
            detail=f"Cart total would exceed your budget of ₹{user['budget']}",
        )
    connection.execute("""
        INSERT INTO cart_items (user_id, dish_id, quantity) VALUES (?, ?, ?)
        ON CONFLICT(user_id, dish_id) DO UPDATE SET quantity = excluded.quantity
    """, (user["id"], item.dish_id, quantity))
    connection.commit()
    connection.close()
    return {"message": "Dish added to cart successfully", "dish_id": item.dish_id, "quantity": quantity}


@router.put("/cart/items/{dish_id}")
def update_cart_item(dish_id: str, update: QuantityUpdate, credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    row = connection.execute(
        "SELECT 1 FROM cart_items WHERE user_id = ? AND dish_id = ?", (user["id"], dish_id)
    ).fetchone()
    if row is None:
        connection.close()
        raise HTTPException(status_code=404, detail="Cart item not found")
    connection.execute(
        "UPDATE cart_items SET quantity = ? WHERE user_id = ? AND dish_id = ?", (update.quantity, user["id"], dish_id)
    )
    connection.commit()
    connection.close()
    return {"dish_id": dish_id, "quantity": update.quantity}


@router.delete("/cart/items/{dish_id}")
def remove_cart_item(dish_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    cursor = connection.execute(
        "DELETE FROM cart_items WHERE user_id = ? AND dish_id = ?", (user["id"], dish_id)
    )
    connection.commit()
    connection.close()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Cart item not found")
    return {"message": "Cart item removed", "dish_id": dish_id}


@router.get("/cart")
def view_cart(credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    rows = connection.execute("""
        SELECT d.id AS dish_id, d.name AS dish_name, d.price, d.prep_minutes,
               d.allergens, d.veg_type, c.quantity, r.id AS restaurant_id,
               r.name AS restaurant_name, r.is_open
        FROM cart_items c JOIN dishes d ON c.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE c.user_id = ?
    """, (user["id"],)).fetchall()
    items = [dict(row) for row in rows]
    connection.close()
    total = round(sum(item["price"] * item["quantity"] for item in items), 2)
    return {
        "items": items,
        "total_items": sum(item["quantity"] for item in items),
        "total_price": total,
        "budget": user["budget"],
        "within_budget": total <= user["budget"],
    }
