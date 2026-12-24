
import json
from pathlib import Path

from .database import get_connection, initialize_database


# Locate the dataset folder
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_DIR / "dataset" / "twiggy_genie_v1"


def load_json(filename):
    """Read a JSON dataset file."""
    file_path = DATASET_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_restaurants(connection):
    """Insert restaurant records into SQLite."""

    restaurants = load_json("restaurants.json")

    connection.executemany("""
        INSERT OR IGNORE INTO restaurants (
            id, name, city, cuisine, description,
            lat, lng, rating, open_hours, is_open, price_band
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            r["id"], r["name"], r["city"], r["cuisine"],
            r["description"], r["lat"], r["lng"],
            r["rating"], r["open_hours"],
            int(r["is_open"]), r["price_band"]
        )
        for r in restaurants
    ])

    print(f"Imported {len(restaurants)} restaurants.")


def seed_dishes(connection):
    """Insert dish records into SQLite."""

    dishes = load_json("dishes.json")

    connection.executemany("""
        INSERT OR IGNORE INTO dishes (
            id, restaurant_id, name, veg_type,
            jain_friendly, spice_level, allergens,
            price, prep_minutes, rating
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            d["id"], d["restaurant_id"], d["name"],
            d["veg_type"], int(d["jain_friendly"]),
            d["spice_level"], json.dumps(d["allergens"]),
            d["price"], d["prep_minutes"], d["rating"]
        )
        for d in dishes
    ])

    print(f"Imported {len(dishes)} dishes.")


def main():
    initialize_database()

    connection = get_connection()

    try:
        seed_restaurants(connection)
        seed_dishes(connection)
        connection.commit()

        restaurant_count = connection.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0]

        dish_count = connection.execute(
            "SELECT COUNT(*) FROM dishes"
        ).fetchone()[0]

        print("\nDatabase verification:")
        print("Restaurants:", restaurant_count)
        print("Dishes:", dish_count)
        print("Dataset imported successfully!")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
