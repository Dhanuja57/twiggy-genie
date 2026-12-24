from app.auth import (
    create_user,
    get_user_by_token
)

from app.cart import (
    add_to_cart,
    view_cart,
    update_cart_item,
    remove_from_cart,
    clear_cart
)

from app.orders import (
    preview_order,
    place_order
)


# Create a separate test user.

created_user = create_user(
    diet="veg",
    allergens=[],
    city="Bengaluru",
    budget=1000,
    address="Test Address"
)

# Retrieve the complete authenticated user profile.

user = get_user_by_token(
    created_user["token"]
)

assert user is not None
assert user["diet"] == "veg"

print("Test user created and authenticated successfully.")


# TEST 1: Add two dosas.

cart = add_to_cart(user, "D0001", 2)

assert cart["total"] == 686
assert cart["items"][0]["quantity"] == 2

print("PASS 1: Add two dishes - Rs. 686")


# TEST 2: Update quantity to one.

cart = update_cart_item(user, "D0001", 1)

assert cart["total"] == 343
assert cart["items"][0]["quantity"] == 1

print("PASS 2: Update quantity - Rs. 343")


# TEST 3: Reject an update exceeding budget.

try:
    update_cart_item(user, "D0001", 4)

except ValueError as error:
    assert "budget" in str(error).lower()
    print("PASS 3: Budget protection")

else:
    raise AssertionError("Budget protection failed")

assert view_cart(user["id"])["total"] == 343


# TEST 4: Create order preview.

preview = preview_order(user)

confirmation_id = preview["confirmation_id"]

assert confirmation_id

print("PASS 4: Order preview generated")


# TEST 5: Modify cart after preview.

cart = update_cart_item(user, "D0001", 2)

assert cart["total"] == 686

print("PASS 5: Cart modified after preview")


# TEST 6: Reject old confirmation.

try:
    place_order(user, confirmation_id)

except ValueError:
    print("PASS 6: Old confirmation rejected")

else:
    raise AssertionError(
        "Unsafe order placement: old confirmation accepted"
    )


# TEST 7: Remove dish.

cart = remove_from_cart(user, "D0001")

assert cart["items"] == []
assert cart["total"] == 0

print("PASS 7: Dish removed successfully")


# TEST 8: Clear cart.

add_to_cart(user, "D0001", 1)

cart = clear_cart(user)

assert cart["items"] == []
assert cart["total"] == 0

print("PASS 8: Cart cleared successfully")


print("\nALL 8 CART EDITING TESTS PASSED!")