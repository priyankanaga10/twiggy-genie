
import time

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.database import get_connection
from backend.routers.cart import get_authenticated_user

router = APIRouter()
security = HTTPBearer()


@router.get("/orders")
def order_history(credentials: HTTPAuthorizationCredentials = Depends(security)):
    user = get_authenticated_user(credentials)
    connection = get_connection()
    rows = connection.execute("""
        SELECT order_id,total_price,status,created_at,eta_minutes
        FROM orders WHERE user_id = ? ORDER BY created_at DESC
    """, (user["id"],)).fetchall()
    connection.close()
    connection = get_connection()
    orders = []
    for row in rows:
        items = connection.execute("""
            SELECT dish_id,dish_name,quantity,unit_price
            FROM order_items WHERE order_id=?
        """, (row["order_id"],)).fetchall()
        orders.append({**dict(row), "items": [dict(item) for item in items]})
    connection.close()
    return {"orders": orders}

# Order status progression (seconds after order placement)
STATUS_STEPS = [
    (10, "ACCEPTED"),
    (20, "PREPARING"),
    (35, "OUT_FOR_DELIVERY"),
    (50, "DELIVERED")
]


def update_order_status(order):
    if order["status"] in ["CANCELLED", "DELIVERED"]:
        return order["status"]

    elapsed = time.time() - order["created_at"]
    current_status = "PLACED"

    for seconds, status in STATUS_STEPS:
        if elapsed >= seconds:
            current_status = status

    return current_status


# Track an order
@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    user = get_authenticated_user(credentials)

    connection = get_connection()

    order = connection.execute("""
        SELECT order_id, total_price, status, created_at, eta_minutes
        FROM orders
        WHERE order_id = ? AND user_id = ?
    """, (order_id, user["id"])).fetchone()

    if order is None:
        connection.close()
        raise HTTPException(status_code=404, detail="Order not found")

    status = update_order_status(order)

    connection.execute("""
        UPDATE orders SET status = ?
        WHERE order_id = ? AND user_id = ?
    """, (status, order_id, user["id"]))

    connection.commit()
    connection.close()

    return {
        "order_id": order_id,
        "total_price": order["total_price"],
        "status": status,
        "estimated_delivery_minutes": order["eta_minutes"],
        "elapsed_seconds": round(time.time() - order["created_at"]),
        "message": f"Your order is currently {status}"
    }


# Cancel an order
@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    user = get_authenticated_user(credentials)

    connection = get_connection()

    order = connection.execute("""
        SELECT * FROM orders
        WHERE order_id = ? AND user_id = ?
    """, (order_id, user["id"])).fetchone()

    if order is None:
        connection.close()
        raise HTTPException(status_code=404, detail="Order not found")

    current_status = update_order_status(order)

    if current_status not in ["PLACED", "ACCEPTED"]:
        connection.close()
        raise HTTPException(
            status_code=400,
            detail="This order can no longer be cancelled"
        )

    connection.execute("""
        UPDATE orders
        SET status = 'CANCELLED'
        WHERE order_id = ? AND user_id = ?
    """, (order_id, user["id"]))

    connection.commit()
    connection.close()

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED"
    }
