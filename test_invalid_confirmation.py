
import json

from app.database import get_connection
from app.orders import place_order

connection = get_connection()

try:
    confirmation = connection.execute("""
        SELECT user_id
        FROM order_confirmations
        ORDER BY created_at DESC
        LIMIT 1
    """).fetchone()

    if not confirmation:
        print("No confirmation found.")

    else:
        user_row = connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (confirmation["user_id"],)
        ).fetchone()

        user = dict(user_row)
        user["allergens"] = json.loads(user["allergens"])

        try:
            place_order(user, "INVALID-TEST-ID")

        except ValueError as error:
            print("Security test passed!")
            print("Result:", error)

finally:
    connection.close()
