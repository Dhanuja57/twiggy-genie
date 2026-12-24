
import json

from app.auth import create_user
from app.database import get_connection
from app.cart import add_to_cart
from app.orders import preview_order, place_order, track_order


# STEP 1: Create a test user
created_user = create_user(
    diet="veg",
    allergens=[],
    city="Chennai",
    budget=500,
    address="Test Address, Chennai"
)

# STEP 2: Retrieve complete user profile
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

print("Complete user profile loaded!")


# STEP 3: Add dish to cart
cart = add_to_cart(user, dish_id="D0001", quantity=1)

print("\nCart total:", cart["total"])


# STEP 4: Preview order
preview = preview_order(user)

print("\nOrder preview generated!")
print("Total:", preview["total"])


# STEP 5: Place order
result = place_order(user, preview["confirmation_id"])

print("\nORDER PLACED SUCCESSFULLY!")
print("Order ID:", result["order_id"])
print("Total:", result["total"])
print("Status:", result["status"])


# STEP 6: Test confirmation reuse
print("\nTesting confirmation ID reuse...")

try:
    place_order(user, preview["confirmation_id"])
    print("ERROR: Reused confirmation was accepted!")

except ValueError as error:
    print("Security test passed!")
    print("Result:", error)


# STEP 7: Test order tracking
print("\nTesting order tracking...")

tracked = track_order(user, result["order_id"])

print("Order tracking successful!")
print("Order ID:", tracked["order"]["id"])
print("Status:", tracked["order"]["status"])
print("Total:", tracked["order"]["total"])
print("Items:", tracked["items"])


print("\nALL TESTS COMPLETED!")


# STEP 8: Test order cancellation
from app.orders import cancel_order

print("\nTesting order cancellation...")

cancelled = cancel_order(
    user,
    result["order_id"]
)

print("Order cancellation successful!")
print("Order ID:", cancelled["order_id"])
print("Status:", cancelled["status"])
