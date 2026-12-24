
import json

from app.auth import create_user
from app.database import get_connection
from app.cart import add_to_cart
from app.orders import (
    preview_order,
    place_order,
    advance_order_status
)

# STEP 1: Create test user
created_user = create_user(
    diet="veg",
    allergens=[],
    city="Chennai",
    budget=500,
    address="Test Address, Chennai"
)

# STEP 2: Load complete user profile
connection = get_connection()

try:
    row = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (created_user["user_id"],)
    ).fetchone()

    user = dict(row)
    user["allergens"] = json.loads(user["allergens"])

finally:
    connection.close()

print("Test user created!")

# STEP 3: Add dish
cart = add_to_cart(
    user,
    dish_id="D0001",
    quantity=1
)

print("Cart total:", cart["total"])

# STEP 4: Preview and place order
preview = preview_order(user)

result = place_order(
    user,
    preview["confirmation_id"]
)

order_id = result["order_id"]

print("\nOrder placed!")
print("Initial status:", result["status"])

# STEP 5: Test all status transitions
expected_statuses = [
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]

for expected in expected_statuses:
    update = advance_order_status(user, order_id)

    print(
        update["previous_status"],
        "->",
        update["status"]
    )

    assert update["status"] == expected

print("\nALL ORDER STATUS TESTS PASSED!")
