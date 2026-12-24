
import sqlite3
from pathlib import Path

# Database file location
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "twiggy.db"


def get_connection():
    """Create and return a database connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create all required database tables."""

    # Ensure the data directory exists
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = get_connection()

    connection.executescript("""

        -- RESTAURANTS TABLE
        CREATE TABLE IF NOT EXISTS restaurants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            cuisine TEXT,
            description TEXT,
            lat REAL,
            lng REAL,
            rating REAL,
            open_hours TEXT,
            is_open INTEGER NOT NULL DEFAULT 1,
            price_band INTEGER
        );

        -- DISHES TABLE
        CREATE TABLE IF NOT EXISTS dishes (
            id TEXT PRIMARY KEY,
            restaurant_id TEXT NOT NULL,
            name TEXT NOT NULL,
            veg_type TEXT NOT NULL,
            jain_friendly INTEGER NOT NULL DEFAULT 0,
            spice_level INTEGER,
            allergens TEXT NOT NULL DEFAULT '[]',
            price REAL NOT NULL,
            prep_minutes INTEGER,
            rating REAL,
            FOREIGN KEY (restaurant_id)
                REFERENCES restaurants(id)
        );

        -- USERS TABLE
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            token TEXT UNIQUE NOT NULL,
            diet TEXT NOT NULL,
            allergens TEXT NOT NULL DEFAULT '[]',
            city TEXT NOT NULL,
            budget REAL NOT NULL,
            address TEXT
        );

        -- CARTS TABLE
        CREATE TABLE IF NOT EXISTS carts (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            FOREIGN KEY (user_id)
                REFERENCES users(id)
        );

        -- CART ITEMS TABLE
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cart_id TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            FOREIGN KEY (cart_id)
                REFERENCES carts(id),
            FOREIGN KEY (dish_id)
                REFERENCES dishes(id),
            UNIQUE(cart_id, dish_id)
        );

        -- ORDERS TABLE
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL,
            confirmation_id TEXT UNIQUE,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id)
                REFERENCES users(id)
        );

        -- ORDER ITEMS TABLE
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            dish_id TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id)
                REFERENCES orders(id),
            FOREIGN KEY (dish_id)
                REFERENCES dishes(id)
        );

        -- ORDER CONFIRMATIONS TABLE
        CREATE TABLE IF NOT EXISTS order_confirmations (
            confirmation_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            cart_id TEXT NOT NULL,
            total REAL NOT NULL,
            delivery_address TEXT,
            items_json TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used_at TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id)
                REFERENCES users(id),
            FOREIGN KEY (cart_id)
                REFERENCES carts(id)
        );

    """)

    connection.commit()
    connection.close()

    print("Database tables created successfully!")


if __name__ == "__main__":
    initialize_database()
