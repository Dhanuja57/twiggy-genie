
import json

from app.database import get_connection
from app.orders import preview_order


connection = get_connection()

try:
    # Find a user who has items in an active cart
    user_row = connection.execute("""
        SELECT u.*
        FROM users u
        JOIN carts c ON c.user_id = u.id
        JOIN cart_items ci ON ci.cart_id = c.id
        WHERE c.status = 'ACTIVE'
        LIMIT 1
    """).fetchone()

    if not user_row:
        print("No user with an active cart containing items was found.")

    else:
        user = dict(user_row)
        user["allergens"] = json.loads(user["allergens"])

        print("Testing order preview...")
        result = preview_order(user)

        print("\nORDER PREVIEW RESULT")
        print(json.dumps(result, indent=2))

finally:
    connection.close()
