
import secrets
from backend.database import get_connection


def create_user(diet, allergens, city, budget, delivery_address=None, delivery_lat=None, delivery_lng=None):
    diet = diet.lower()
    if diet == "non-veg":
        diet = "nonveg"
    allergens = [str(a).strip().lower() for a in allergens if str(a).strip()]
    token = secrets.token_urlsafe(32)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT UNIQUE NOT NULL,
            diet TEXT NOT NULL,
            allergens TEXT,
            city TEXT NOT NULL,
            budget REAL,
            delivery_address TEXT,
            delivery_lat REAL,
            delivery_lng REAL
        )
    """)

    cursor.execute("""
        INSERT INTO users (
            token, diet, allergens, city, budget,
            delivery_address, delivery_lat, delivery_lng
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        token,
        diet,
        ",".join(allergens),
        city,
        budget,
        delivery_address,
        delivery_lat,
        delivery_lng
    ))

    connection.commit()
    connection.close()

    return token


def get_user_by_token(token):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE token = ?",
        (token,)
    )

    user = cursor.fetchone()
    connection.close()

    return user
