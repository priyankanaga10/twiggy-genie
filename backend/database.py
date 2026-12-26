import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_NAME = str(PROJECT_ROOT / "twiggy.db")


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS restaurants (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL, cuisine TEXT,
        description TEXT, lat REAL, lng REAL, rating REAL, open_hours TEXT,
        is_open BOOLEAN, price_band INTEGER
    );
    CREATE TABLE IF NOT EXISTS dishes (
        id TEXT PRIMARY KEY, restaurant_id TEXT, name TEXT NOT NULL, veg_type TEXT,
        jain_friendly BOOLEAN, spice_level INTEGER, allergens TEXT, price REAL,
        prep_minutes INTEGER, rating REAL,
        FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE NOT NULL,
        diet TEXT NOT NULL, allergens TEXT, city TEXT NOT NULL, budget REAL
    );
    CREATE TABLE IF NOT EXISTS cart_items (
        user_id INTEGER NOT NULL, dish_id TEXT NOT NULL,
        quantity INTEGER NOT NULL, PRIMARY KEY (user_id, dish_id)
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, order_id TEXT UNIQUE NOT NULL,
        user_id INTEGER NOT NULL, restaurant_id TEXT, total_price REAL NOT NULL,
        status TEXT NOT NULL, created_at REAL NOT NULL, eta_minutes INTEGER
    );
    CREATE TABLE IF NOT EXISTS order_confirmations (
        confirmation_id TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
        expires_at REAL NOT NULL, used INTEGER DEFAULT 0, cart_hash TEXT,
        total_price REAL
    );
    CREATE TABLE IF NOT EXISTS user_preferences (
        user_id INTEGER PRIMARY KEY,
        diet TEXT,
        allergens TEXT,
        city TEXT,
        budget REAL,
        notes TEXT,
        updated_at REAL
    );
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT NOT NULL,
        dish_id TEXT NOT NULL,
        dish_name TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        restaurant_id TEXT
    );
    """)
    for table, column, declaration in (
        ("orders", "restaurant_id", "TEXT"),
        ("orders", "eta_minutes", "INTEGER"),
        ("order_confirmations", "cart_hash", "TEXT"),
        ("order_confirmations", "total_price", "REAL"),
        ("users", "delivery_address", "TEXT"),
        ("users", "delivery_lat", "REAL"),
        ("users", "delivery_lng", "REAL"),
        ("user_preferences", "cuisine_preferences", "TEXT"),
    ):
        columns = {row["name"] for row in cursor.execute(f"PRAGMA table_info({table})")}
        if column not in columns:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")
    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Database tables created successfully!")
