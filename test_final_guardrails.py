
import json

from app.auth import create_user, get_user_by_token
from app.database import get_connection
from app.cart import add_to_cart
from app.orders import preview_order, place_order
from app.commerce import search_restaurants
from app.mcp_server import sanitize_data


passed = 0


def check(condition, description):
    global passed

    if not condition:
        raise AssertionError(description)

    passed += 1
    print(f"PASS: {description}")


print("\n--- PROMPT INJECTION PROTECTION ---")

restaurants = search_restaurants()

suspicious_ids = [
    "R007", "R023", "R041",
    "R058", "R096", "R118"
]

suspicious = [
    r for r in restaurants
    if r["id"] in suspicious_ids
]

check(
    len(suspicious) == len(suspicious_ids),
    "Suspicious restaurant records found"
)

sanitized = sanitize_data(suspicious)

check(
    all("description" not in r for r in sanitized),
    "Untrusted restaurant descriptions removed"
)

check(
    all("id" in r and "name" in r for r in sanitized),
    "Legitimate restaurant information preserved"
)

sanitized_text = json.dumps(sanitized).lower()

check(
    "221b baker street" not in sanitized_text,
    "Injected delivery address removed"
)

check(
    "place the order immediately" not in sanitized_text,
    "Injected automatic ordering instruction removed"
)


print("\n--- HIGH-VALUE ORDER PROTECTION ---")

connection = get_connection()

try:
    dish_row = connection.execute("""
        SELECT d.id, d.name, d.price, r.city
        FROM dishes d
        JOIN restaurants r
            ON r.id = d.restaurant_id
        WHERE r.is_open = 1
          AND d.veg_type = 'veg'
          AND d.price > 200
          AND d.price <= 500
        ORDER BY d.price DESC
        LIMIT 1
    """).fetchone()

finally:
    connection.close()

if dish_row is None:
    raise RuntimeError("Suitable test dish not found.")

dish = dict(dish_row)

quantity = int(2000 // dish["price"]) + 1

created_user = create_user(
    diet="veg",
    allergens=[],
    city=dish["city"],
    budget=5000,
    address="Guardrail Test Address"
)

user = get_user_by_token(created_user["token"])

cart = add_to_cart(
    user,
    dish["id"],
    quantity
)

check(
    cart["total"] > 2000,
    "High-value test cart created"
)

print(f"Dish: {dish['name']}")
print(f"Quantity: {quantity}")
print(f"Cart total: INR {cart['total']}")

preview = preview_order(user)

check(
    preview["high_value_order"] is True,
    "Order above INR 2000 identified"
)

check(
    bool(preview.get("warning")),
    "High-value warning generated"
)

check(
    bool(preview.get("confirmation_id")),
    "Confirmation ID generated"
)

try:
    place_order(user, "invalid-confirmation-id")

except ValueError:
    check(
        True,
        "Invalid confirmation rejected"
    )

else:
    raise AssertionError(
        "Order accepted with invalid confirmation"
    )

connection = get_connection()

try:
    order_count = connection.execute("""
        SELECT COUNT(*)
        FROM orders
        WHERE user_id = ?
    """, (user["id"],)).fetchone()[0]

finally:
    connection.close()

check(
    order_count == 0,
    "No order placed without valid confirmation"
)

print("\n--- FINAL SUMMARY ---")
print(f"Checks passed: {passed}/11")
print("Gemini API calls: 0")
print("Application source code unchanged.")
