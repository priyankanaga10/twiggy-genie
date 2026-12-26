import hashlib
import json
import math
import secrets
import time

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.database import get_connection
from backend.routers.cart import get_authenticated_user, validate_dish

router = APIRouter()
security = HTTPBearer()


def cart_snapshot(connection, user_id):
    rows = connection.execute("""
        SELECT c.dish_id, c.quantity, d.restaurant_id
        FROM cart_items c JOIN dishes d ON c.dish_id = d.id
        WHERE c.user_id = ?
        ORDER BY c.dish_id
    """, (user_id,)).fetchall()
    if not rows:
        return None, []
    snapshot = [{"dish_id": r["dish_id"], "quantity": r["quantity"]} for r in rows]
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest(), snapshot


def haversine_km(lat1, lng1, lat2, lng2):
    if None in (lat1, lng1, lat2, lng2):
        return 5.0
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat, dlng = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlng / 2) ** 2
    return r * 2 * math.asin(math.sqrt(a))


@router.post("/orders/preview")
def preview_order(
    confirmed_over_budget: bool = False,
    user_lat: float = None,
    user_lng: float = None,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user = get_authenticated_user(credentials)
    if user_lat is None and "delivery_lat" in user.keys():
        user_lat = user["delivery_lat"]
    if user_lng is None and "delivery_lng" in user.keys():
        user_lng = user["delivery_lng"]
    connection = get_connection()
    cart = connection.execute("""
        SELECT c.quantity, d.id, d.name, d.price, d.prep_minutes,
               d.restaurant_id, r.name AS restaurant_name, r.lat, r.lng, r.is_open
        FROM cart_items c JOIN dishes d ON c.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE c.user_id = ?
    """, (user["id"],)).fetchall()
    if not cart:
        connection.close()
        raise HTTPException(status_code=400, detail="Cart is empty")
    restaurants = {row["restaurant_id"] for row in cart}
    if len(restaurants) != 1:
        connection.close()
        raise HTTPException(status_code=400, detail="Cart may contain dishes from only one restaurant")
    for row in cart:
        dish = connection.execute("SELECT * FROM dishes WHERE id = ?", (row["id"],)).fetchone()
        restaurant = connection.execute("SELECT * FROM restaurants WHERE id = ?", (row["restaurant_id"],)).fetchone()
        try:
            validate_dish(dish, restaurant, user)
        except HTTPException:
            connection.close()
            raise
    total = round(sum(row["price"] * row["quantity"] for row in cart), 2)
    if total > user["budget"]:
        connection.close()
        raise HTTPException(status_code=400, detail=f"Order total exceeds your budget of ₹{user['budget']}")
    if total > 2000 and not confirmed_over_budget:
        connection.close()
        raise HTTPException(status_code=400, detail="Order exceeds ₹2000; additional confirmation is required")
    prep = max(row["prep_minutes"] or 0 for row in cart)
    restaurant_coords_available = cart[0]["lat"] is not None and cart[0]["lng"] is not None
    delivery_coords_available = user_lat is not None and user_lng is not None
    if restaurant_coords_available and delivery_coords_available:
        travel_km = haversine_km(user_lat, user_lng, cart[0]["lat"], cart[0]["lng"])
        eta = int(round(prep + 10 + travel_km / 30 * 60))
        eta_note = f"Estimated from restaurant/delivery coordinates ({travel_km:.1f} km straight-line)"
    else:
        eta = None
        eta_note = "Exact ETA unavailable: delivery coordinates were not provided"
    cart_hash, _ = cart_snapshot(connection, user["id"])
    confirmation_id = secrets.token_urlsafe(16)
    connection.execute("""
        INSERT INTO order_confirmations
        (confirmation_id, user_id, expires_at, used, cart_hash, total_price)
        VALUES (?, ?, ?, 0, ?, ?)
    """, (confirmation_id, user["id"], time.time() + 300, cart_hash, total))
    connection.commit()
    connection.close()
    return {
        "message": "Order preview created. Please confirm before placing.",
        "items": [{"dish_id": r["id"], "dish_name": r["name"], "quantity": r["quantity"], "price": r["price"], "restaurant_name": r["restaurant_name"]} for r in cart],
        "total_price": total,
        "estimated_delivery_minutes": eta,
        "eta": None if eta is None else {"minutes": eta, "method": "coordinate_estimate", "note": eta_note},
        "eta_note": eta_note,
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 300,
    }


@router.post("/orders/place")
def place_order(
    confirmation_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    confirmation = connection.execute("""
        SELECT * FROM order_confirmations
        WHERE confirmation_id = ? AND user_id = ? AND used = 0
    """, (confirmation_id, user["id"])).fetchone()
    if confirmation is None:
        connection.close()
        raise HTTPException(status_code=400, detail="Invalid or already used confirmation ID")
    if confirmation["expires_at"] < time.time():
        connection.close()
        raise HTTPException(status_code=400, detail="Confirmation ID has expired")
    cart_hash, _ = cart_snapshot(connection, user["id"])
    if not cart_hash or cart_hash != confirmation["cart_hash"]:
        connection.close()
        raise HTTPException(status_code=409, detail="Cart changed after preview")
    cart = connection.execute("""
        SELECT c.quantity, d.*, r.name AS restaurant_name, r.is_open
        FROM cart_items c JOIN dishes d ON c.dish_id = d.id
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE c.user_id = ?
    """, (user["id"],)).fetchall()
    total = round(sum(row["price"] * row["quantity"] for row in cart), 2)
    if abs(total - confirmation["total_price"]) > 0.001:
        connection.close()
        raise HTTPException(status_code=409, detail="Preview total does not match cart")
    for row in cart:
        restaurant = connection.execute("SELECT * FROM restaurants WHERE id = ?", (row["restaurant_id"],)).fetchone()
        try:
            validate_dish(row, restaurant, user)
        except HTTPException:
            connection.close()
            raise
    restaurant_id = cart[0]["restaurant_id"]
    restaurant = connection.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
    eta = None
    order_id = "ORD-" + secrets.token_hex(4).upper()
    try:
        connection.execute("BEGIN")
        connection.execute("UPDATE order_confirmations SET used = 1 WHERE confirmation_id = ?", (confirmation_id,))
        connection.execute("""
            INSERT INTO orders (order_id, user_id, restaurant_id, total_price, status, created_at, eta_minutes)
            VALUES (?, ?, ?, ?, 'PLACED', ?, ?)
        """, (order_id, user["id"], restaurant_id, total, time.time(), eta))
        for row in cart:
            connection.execute("""
                INSERT INTO order_items (order_id,dish_id,dish_name,quantity,unit_price,restaurant_id)
                VALUES (?,?,?,?,?,?)
            """, (order_id, row["id"], row["name"], row["quantity"], row["price"], row["restaurant_id"]))
        connection.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))
        connection.commit()
    except Exception:
        connection.rollback()
        connection.close()
        raise
    connection.close()
    return {
        "message": "Order placed successfully",
        "order_id": order_id,
        "total_price": total,
        "status": "PLACED",
        "estimated_delivery_minutes": eta,
        "eta_note": "Exact ETA unavailable until delivery coordinates are provided",
    }
