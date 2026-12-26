
from fastapi import APIRouter
from backend.database import get_connection

router = APIRouter()


@router.get("/restaurants")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    min_rating: float = 0,
    veg_only: bool = False,
    open_only: bool = False,
):
    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT *
        FROM restaurants
        WHERE rating >= ?
    """

    params = [min_rating]

    if city:
        query += " AND LOWER(city) = LOWER(?)"
        params.append(city)

    if cuisine:
        query += " AND LOWER(cuisine) LIKE LOWER(?)"
        params.append(f"%{cuisine}%")
    if open_only:
        query += " AND COALESCE(is_open, 0) = 1"

    if veg_only:
        query += """
            AND EXISTS (
                SELECT 1 FROM dishes
                WHERE dishes.restaurant_id = restaurants.id
                AND LOWER(dishes.veg_type) IN ('veg', 'egg')
            )
        """

    cursor.execute(query, params)
    results = cursor.fetchall()

    restaurants = [dict(row) for row in results]

    connection.close()

    return {
        "count": len(restaurants),
        "restaurants": restaurants
    }
