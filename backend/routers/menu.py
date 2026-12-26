
import json
from fastapi import APIRouter, HTTPException
from backend.database import get_connection

router = APIRouter()


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    # Check whether restaurant exists
    cursor.execute(
        "SELECT * FROM restaurants WHERE id = ?",
        (restaurant_id,)
    )

    restaurant = cursor.fetchone()

    if restaurant is None:
        connection.close()
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    # Get all dishes for this restaurant
    cursor.execute(
        "SELECT * FROM dishes WHERE restaurant_id = ?",
        (restaurant_id,)
    )

    dishes = cursor.fetchall()

    menu = []

    for dish in dishes:
        item = dict(dish)
        item["allergens"] = json.loads(item["allergens"])
        menu.append(item)

    connection.close()

    return {
        "restaurant": dict(restaurant),
        "total_dishes": len(menu),
        "menu": menu
    }
