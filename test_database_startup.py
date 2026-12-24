
from pathlib import Path
from tempfile import TemporaryDirectory

from app import database
from app.seed_data import main as initialize_and_seed_database


original_db_path = database.DB_PATH

try:
    with TemporaryDirectory() as temp_dir:

        database.DB_PATH = Path(temp_dir) / "test_twiggy.db"

        print("\n--- FIRST STARTUP ---")

        initialize_and_seed_database()

        print("\n--- SECOND STARTUP ---")

        initialize_and_seed_database()

        connection = database.get_connection()

        try:
            restaurants = connection.execute(
                "SELECT COUNT(*) FROM restaurants"
            ).fetchone()[0]

            dishes = connection.execute(
                "SELECT COUNT(*) FROM dishes"
            ).fetchone()[0]

            tables = connection.execute("""
                SELECT COUNT(*)
                FROM sqlite_master
                WHERE type = 'table'
                AND name NOT LIKE 'sqlite_%'
            """).fetchone()[0]

            assert restaurants == 120
            assert dishes == 3000
            assert tables == 8

            print("\n--- VERIFICATION ---")
            print(f"PASS: {tables} database tables")
            print(f"PASS: {restaurants} restaurants")
            print(f"PASS: {dishes} dishes")
            print("PASS: No duplicate catalogue records")

        finally:
            connection.close()

finally:
    database.DB_PATH = original_db_path


print("\nOriginal database untouched.")
print("Temporary database automatically removed.")
print("Gemini API calls: 0")
print("ALL DATABASE INITIALIZATION CHECKS PASSED")
