import json
import uuid

from .database import get_connection


MAX_QUANTITY = 20


# --------------------------------------------------
# GET ACTIVE CART
# --------------------------------------------------

def get_active_cart(connection, user_id):

    return connection.execute(
        """
        SELECT * FROM carts
        WHERE user_id = ? AND status = 'ACTIVE'
        LIMIT 1
        """,
        (user_id,)
    ).fetchone()


# --------------------------------------------------
# GET OR CREATE CART
# --------------------------------------------------

def get_or_create_cart(user_id):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        cart = get_active_cart(connection, user_id)

        if cart:
            connection.commit()
            return dict(cart)

        cart_id = str(uuid.uuid4())

        connection.execute(
            """
            INSERT INTO carts (id, user_id, status)
            VALUES (?, ?, 'ACTIVE')
            """,
            (cart_id, user_id)
        )

        connection.commit()

        return {
            "id": cart_id,
            "user_id": user_id,
            "status": "ACTIVE"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# DISH SAFETY VALIDATION
# --------------------------------------------------

def validate_dish_safety(user, dish):

    if not dish["is_open"]:
        raise ValueError(
            "This restaurant is currently closed"
        )

    diet = user["diet"]
    veg_type = dish["veg_type"]

    if diet == "veg" and veg_type != "veg":
        raise ValueError(
            "This dish does not match your vegetarian diet"
        )

    if diet == "jain":

        if veg_type != "veg" or not dish["jain_friendly"]:
            raise ValueError(
                "This dish is not Jain-friendly"
            )

    if diet == "eggetarian" and veg_type == "nonveg":
        raise ValueError(
            "This dish does not match your eggetarian diet"
        )

    dish_allergens = dish["allergens"]

    if isinstance(dish_allergens, str):
        dish_allergens = json.loads(dish_allergens)

    user_allergens = {
        item.strip().lower()
        for item in user["allergens"]
    }

    unsafe_allergens = [
        item for item in dish_allergens
        if item.strip().lower() in user_allergens
    ]

    if unsafe_allergens:
        raise ValueError(
            "Allergen safety violation: "
            + ", ".join(unsafe_allergens)
        )


# --------------------------------------------------
# GET DISH
# --------------------------------------------------

def get_cart_dish(connection, dish_id):

    dish = connection.execute(
        """
        SELECT d.*,
               r.name AS restaurant_name,
               r.is_open
        FROM dishes d
        JOIN restaurants r ON d.restaurant_id = r.id
        WHERE d.id = ?
        """,
        (dish_id,)
    ).fetchone()

    if not dish:
        raise ValueError("Dish not found")

    return dict(dish)


# --------------------------------------------------
# CALCULATE CART TOTAL
# --------------------------------------------------

def calculate_cart_total(connection, cart_id):

    total = connection.execute(
        """
        SELECT COALESCE(SUM(d.price * ci.quantity), 0)
        FROM cart_items ci
        JOIN dishes d ON ci.dish_id = d.id
        WHERE ci.cart_id = ?
        """,
        (cart_id,)
    ).fetchone()[0]

    return round(total, 2)


# --------------------------------------------------
# INVALIDATE OLD ORDER PREVIEWS
# --------------------------------------------------

def invalidate_order_previews(connection, cart_id):

    connection.execute(
        """
        DELETE FROM order_confirmations
        WHERE cart_id = ?
        AND used_at IS NULL
        """,
        (cart_id,)
    )


# --------------------------------------------------
# VIEW CART
# --------------------------------------------------

def view_cart(user_id):

    connection = get_connection()

    try:
        cart = get_active_cart(connection, user_id)

        if not cart:
            return {
                "items": [],
                "total": 0
            }

        rows = connection.execute(
            """
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.price,
                d.veg_type,
                ci.quantity,
                r.id AS restaurant_id,
                r.name AS restaurant_name
            FROM cart_items ci
            JOIN dishes d ON ci.dish_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE ci.cart_id = ?
            ORDER BY d.id
            """,
            (cart["id"],)
        ).fetchall()

        items = [dict(row) for row in rows]

        total = sum(
            item["price"] * item["quantity"]
            for item in items
        )

        return {
            "cart_id": cart["id"],
            "items": items,
            "total": round(total, 2)
        }

    finally:
        connection.close()


# --------------------------------------------------
# ADD TO CART
# --------------------------------------------------

def add_to_cart(user, dish_id, quantity):

    if type(quantity) is not int or not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError(
            "Quantity must be between 1 and 20"
        )

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        dish = get_cart_dish(connection, dish_id)

        validate_dish_safety(user, dish)

        cart = get_active_cart(
            connection,
            user["id"]
        )

        if not cart:

            cart_id = str(uuid.uuid4())

            connection.execute(
                """
                INSERT INTO carts (id, user_id, status)
                VALUES (?, ?, 'ACTIVE')
                """,
                (cart_id, user["id"])
            )

        else:
            cart_id = cart["id"]

        # Keep one restaurant per cart.

        existing = connection.execute(
            """
            SELECT d.restaurant_id
            FROM cart_items ci
            JOIN dishes d ON ci.dish_id = d.id
            WHERE ci.cart_id = ?
            LIMIT 1
            """,
            (cart_id,)
        ).fetchone()

        if existing and existing["restaurant_id"] != dish["restaurant_id"]:
            raise ValueError(
                "Your cart already contains items "
                "from another restaurant"
            )

        existing_item = connection.execute(
            """
            SELECT quantity FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart_id, dish_id)
        ).fetchone()

        old_quantity = (
            existing_item["quantity"]
            if existing_item else 0
        )

        new_quantity = old_quantity + quantity

        if new_quantity > MAX_QUANTITY:
            raise ValueError(
                "Maximum quantity per dish is 20"
            )

        current_total = calculate_cart_total(
            connection,
            cart_id
        )

        new_total = round(
            current_total + dish["price"] * quantity,
            2
        )

        if new_total > user["budget"]:
            raise ValueError(
                f"Budget exceeded. "
                f"Your budget is Rs. {user['budget']}"
            )

        if existing_item:

            connection.execute(
                """
                UPDATE cart_items
                SET quantity = ?
                WHERE cart_id = ? AND dish_id = ?
                """,
                (new_quantity, cart_id, dish_id)
            )

        else:

            connection.execute(
                """
                INSERT INTO cart_items
                (cart_id, dish_id, quantity)
                VALUES (?, ?, ?)
                """,
                (cart_id, dish_id, quantity)
            )

        invalidate_order_previews(
            connection,
            cart_id
        )

        connection.commit()

        return view_cart(user["id"])

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# UPDATE ITEM QUANTITY
# --------------------------------------------------

def update_cart_item(user, dish_id, quantity):

    if type(quantity) is not int or not 0 <= quantity <= MAX_QUANTITY:
        raise ValueError(
            "Quantity must be between 0 and 20"
        )

    if quantity == 0:
        return remove_from_cart(user, dish_id)

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        cart = get_active_cart(
            connection,
            user["id"]
        )

        if not cart:
            raise ValueError("Cart is empty")

        cart_id = cart["id"]

        existing_item = connection.execute(
            """
            SELECT quantity FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart_id, dish_id)
        ).fetchone()

        if not existing_item:
            raise ValueError("Dish is not in your cart")

        dish = get_cart_dish(connection, dish_id)

        validate_dish_safety(user, dish)

        current_total = calculate_cart_total(
            connection,
            cart_id
        )

        old_quantity = existing_item["quantity"]

        new_total = round(
            current_total
            - dish["price"] * old_quantity
            + dish["price"] * quantity,
            2
        )

        if new_total > user["budget"]:
            raise ValueError(
                f"Budget exceeded. "
                f"Your budget is Rs. {user['budget']}"
            )

        connection.execute(
            """
            UPDATE cart_items
            SET quantity = ?
            WHERE cart_id = ? AND dish_id = ?
            """,
            (quantity, cart_id, dish_id)
        )

        invalidate_order_previews(
            connection,
            cart_id
        )

        connection.commit()

        return view_cart(user["id"])

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# REMOVE ITEM FROM CART
# --------------------------------------------------

def remove_from_cart(user, dish_id):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        cart = get_active_cart(
            connection,
            user["id"]
        )

        if not cart:
            raise ValueError("Cart is empty")

        cart_id = cart["id"]

        result = connection.execute(
            """
            DELETE FROM cart_items
            WHERE cart_id = ? AND dish_id = ?
            """,
            (cart_id, dish_id)
        )

        if result.rowcount == 0:
            raise ValueError("Dish is not in your cart")

        invalidate_order_previews(
            connection,
            cart_id
        )

        connection.commit()

        return view_cart(user["id"])

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# CLEAR CART
# --------------------------------------------------

def clear_cart(user):

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        cart = get_active_cart(
            connection,
            user["id"]
        )

        if not cart:

            connection.commit()

            return {
                "items": [],
                "total": 0
            }

        cart_id = cart["id"]

        connection.execute(
            """
            DELETE FROM cart_items
            WHERE cart_id = ?
            """,
            (cart_id,)
        )

        invalidate_order_previews(
            connection,
            cart_id
        )

        connection.commit()

        return view_cart(user["id"])

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()