
import json
from pathlib import Path
from database import get_connection, create_tables

# Find the dataset folder
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"


def import_restaurants():
    with open(DATA_DIR / "restaurants.json", "r", encoding="utf-8") as file:
        restaurants = json.load(file)

    connection = get_connection()
    cursor = connection.cursor()

    for restaurant in restaurants:
        cursor.execute("""
            INSERT OR REPLACE INTO restaurants
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            restaurant["id"],
            restaurant["name"],
            restaurant["city"],
            restaurant["cuisine"],
            restaurant["description"],
            restaurant["lat"],
            restaurant["lng"],
            restaurant["rating"],
            restaurant["open_hours"],
            restaurant["is_open"],
            restaurant["price_band"]
        ))

    connection.commit()
    connection.close()
    print(f"Imported {len(restaurants)} restaurants!")


def import_dishes():
    with open(DATA_DIR / "dishes.json", "r", encoding="utf-8") as file:
        dishes = json.load(file)

    connection = get_connection()
    cursor = connection.cursor()

    for dish in dishes:
        cursor.execute("""
            INSERT OR REPLACE INTO dishes
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dish["id"],
            dish["restaurant_id"],
            dish["name"],
            dish["veg_type"],
            dish["jain_friendly"],
            dish["spice_level"],
            json.dumps(dish["allergens"]),
            dish["price"],
            dish["prep_minutes"],
            dish["rating"]
        ))

    connection.commit()
    connection.close()
    print(f"Imported {len(dishes)} dishes!")


if __name__ == "__main__":
    create_tables()
    import_restaurants()
    import_dishes()
    print("Dataset import completed!")
