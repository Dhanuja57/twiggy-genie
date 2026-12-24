
import json
import uuid
import secrets

from datetime import datetime, timedelta, timezone

from .database import get_connection
from .cart import validate_dish_safety


CONFIRMATION_EXPIRY_MINUTES = 10
HIGH_VALUE_THRESHOLD = 2000


def current_time():
    """Return the current UTC time."""
    return datetime.now(timezone.utc)


# --------------------------------------------------
# ORDER PREVIEW
# --------------------------------------------------

def preview_order(user):
    """Generate an order preview without placing the order."""

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        cart = connection.execute(
            """
            SELECT * FROM carts
            WHERE user_id = ? AND status = 'ACTIVE'
            LIMIT 1
            """,
            (user["id"],)
        ).fetchone()

        if not cart:
            raise ValueError("Your cart is empty")

        rows = connection.execute(
            """
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.price,
                d.veg_type,
                d.jain_friendly,
                d.allergens,
                d.prep_minutes,
                ci.quantity,
                r.id AS restaurant_id,
                r.name AS restaurant_name,
                r.is_open
            FROM cart_items ci
            JOIN dishes d ON ci.dish_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE ci.cart_id = ?
            ORDER BY d.id
            """,
            (cart["id"],)
        ).fetchall()

        if not rows:
            raise ValueError("Your cart is empty")

        items = [dict(row) for row in rows]

        # Revalidate diet, allergens and restaurant availability.

        for item in items:
            validate_dish_safety(user, item)

        total = round(
            sum(item["price"] * item["quantity"] for item in items),
            2
        )

        if total > user["budget"]:
            raise ValueError(
                f'Budget exceeded. Your budget is Rs. {user["budget"]}'
            )

        snapshot_items = []

        for item in items:
            snapshot_items.append({
                "dish_id": item["dish_id"],
                "dish_name": item["dish_name"],
                "restaurant_id": item["restaurant_id"],
                "restaurant_name": item["restaurant_name"],
                "price": item["price"],
                "quantity": item["quantity"]
            })

        confirmation_id = secrets.token_urlsafe(24)

        now = current_time()
        created_at = now.isoformat()

        expires_at = (
            now + timedelta(minutes=CONFIRMATION_EXPIRY_MINUTES)
        ).isoformat()

        connection.execute(
            """
            INSERT INTO order_confirmations (
                confirmation_id, user_id, cart_id, total,
                delivery_address, items_json, expires_at,
                used_at, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            (
                confirmation_id,
                user["id"],
                cart["id"],
                total,
                user.get("address"),
                json.dumps(snapshot_items),
                expires_at,
                created_at
            )
        )

        connection.commit()

        return {
            "message": "Order preview created. Please confirm before placing.",
            "confirmation_id": confirmation_id,
            "expires_at": expires_at,
            "delivery_address": user.get("address"),
            "items": snapshot_items,
            "total": total,
            "currency": "INR",
            "high_value_order": total > HIGH_VALUE_THRESHOLD,
            "warning": (
                "Order exceeds Rs. 2000. Review the total and explicitly confirm before placing."
                if total > HIGH_VALUE_THRESHOLD else None
            ),
            "status": "AWAITING_CONFIRMATION"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# PLACE ORDER
# --------------------------------------------------

def place_order(user, confirmation_id):
    """Place an order using a valid, single-use confirmation ID."""

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        confirmation = connection.execute(
            """
            SELECT * FROM order_confirmations
            WHERE confirmation_id = ? AND user_id = ?
            """,
            (confirmation_id, user["id"])
        ).fetchone()

        if not confirmation:
            raise ValueError("Invalid confirmation ID")

        if confirmation["used_at"] is not None:
            raise ValueError("This confirmation ID has already been used")

        now = current_time()

        expires_at = datetime.fromisoformat(
            confirmation["expires_at"]
        )

        if now >= expires_at:
            raise ValueError(
                "Confirmation expired. Please preview your order again"
            )

        # Prevent delivery address changes after confirmation.

        if confirmation["delivery_address"] != user.get("address"):
            raise ValueError(
                "Delivery address changed. Please preview again"
            )

        cart = connection.execute(
            """
            SELECT * FROM carts
            WHERE id = ? AND user_id = ? AND status = 'ACTIVE'
            """,
            (confirmation["cart_id"], user["id"])
        ).fetchone()

        if not cart:
            raise ValueError(
                "Your cart is no longer active. Please preview again"
            )

        rows = connection.execute(
            """
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.price,
                d.restaurant_id,
                d.veg_type,
                d.jain_friendly,
                d.allergens,
                r.name AS restaurant_name,
                r.is_open,
                ci.quantity
            FROM cart_items ci
            JOIN dishes d ON ci.dish_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE ci.cart_id = ?
            ORDER BY d.id
            """,
            (cart["id"],)
        ).fetchall()

        current_items = []

        for row in rows:

            item = dict(row)

            # Final safety validation before placing the order.

            validate_dish_safety(user, item)

            current_items.append({
                "dish_id": item["dish_id"],
                "dish_name": item["dish_name"],
                "restaurant_id": item["restaurant_id"],
                "restaurant_name": item["restaurant_name"],
                "price": item["price"],
                "quantity": item["quantity"]
            })

        if not current_items:
            raise ValueError("Your cart is empty")

        confirmed_items = json.loads(
            confirmation["items_json"]
        )

        if current_items != confirmed_items:
            raise ValueError(
                "Your cart has changed. Please preview and confirm again"
            )

        total = round(
            sum(
                item["price"] * item["quantity"]
                for item in current_items
            ),
            2
        )

        if total != confirmation["total"]:
            raise ValueError(
                "Order total has changed. Please preview again"
            )

        if total > user["budget"]:
            raise ValueError(
                "Order exceeds your allowed budget"
            )

        order_id = str(uuid.uuid4())
        created_at = now.isoformat()

        connection.execute(
            """
            INSERT INTO orders (
                id, user_id, total, status,
                confirmation_id, created_at
            )
            VALUES (?, ?, ?, 'PLACED', ?, ?)
            """,
            (
                order_id,
                user["id"],
                total,
                confirmation_id,
                created_at
            )
        )

        for item in current_items:

            connection.execute(
                """
                INSERT INTO order_items (
                    order_id, dish_id, quantity, price
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    order_id,
                    item["dish_id"],
                    item["quantity"],
                    item["price"]
                )
            )

        # Mark confirmation as used.

        connection.execute(
            """
            UPDATE order_confirmations
            SET used_at = ?
            WHERE confirmation_id = ?
            """,
            (created_at, confirmation_id)
        )

        # Close the active cart.

        connection.execute(
            """
            UPDATE carts
            SET status = 'ORDERED'
            WHERE id = ?
            """,
            (cart["id"],)
        )

        connection.commit()

        return {
            "message": "Order placed successfully!",
            "order_id": order_id,
            "total": total,
            "currency": "INR",
            "status": "PLACED",
            "created_at": created_at
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# TRACK ORDER
# --------------------------------------------------

def track_order(user, order_id):
    """Get order details belonging to the authenticated user."""

    connection = get_connection()

    try:
        order = connection.execute(
            """
            SELECT * FROM orders
            WHERE id = ? AND user_id = ?
            """,
            (order_id, user["id"])
        ).fetchone()

        if not order:
            raise ValueError("Order not found")

        items = connection.execute(
            """
            SELECT
                oi.dish_id,
                d.name AS dish_name,
                oi.quantity,
                oi.price
            FROM order_items oi
            JOIN dishes d ON oi.dish_id = d.id
            WHERE oi.order_id = ?
            """,
            (order_id,)
        ).fetchall()

        return {
            "order": dict(order),
            "items": [dict(item) for item in items]
        }

    finally:
        connection.close()


# --------------------------------------------------
# CANCEL ORDER
# --------------------------------------------------

def cancel_order(user, order_id):
    """Cancel an order before preparation begins."""

    connection = get_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = connection.execute(
            """
            SELECT * FROM orders
            WHERE id = ? AND user_id = ?
            """,
            (order_id, user["id"])
        ).fetchone()

        if not order:
            raise ValueError("Order not found")

        if order["status"] not in ["PLACED", "ACCEPTED"]:
            raise ValueError(
                "This order can no longer be cancelled"
            )

        connection.execute(
            """
            UPDATE orders
            SET status = 'CANCELLED'
            WHERE id = ? AND user_id = ?
            """,
            (order_id, user["id"])
        )

        connection.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order_id,
            "status": "CANCELLED"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# ORDER STATUS SIMULATOR
# --------------------------------------------------

def advance_order_status(user, order_id):
    """
    Simulate the restaurant order lifecycle.
    Move an order to its next valid status.
    """

    connection = get_connection()

    status_flow = {
        "PLACED": "ACCEPTED",
        "ACCEPTED": "PREPARING",
        "PREPARING": "OUT_FOR_DELIVERY",
        "OUT_FOR_DELIVERY": "DELIVERED"
    }

    try:
        connection.execute("BEGIN IMMEDIATE")

        order = connection.execute(
            """
            SELECT * FROM orders
            WHERE id = ? AND user_id = ?
            """,
            (order_id, user["id"])
        ).fetchone()

        if not order:
            raise ValueError("Order not found")

        current_status = order["status"]

        if current_status not in status_flow:
            raise ValueError(
                f"Cannot advance order from status: {current_status}"
            )

        next_status = status_flow[current_status]

        connection.execute(
            """
            UPDATE orders
            SET status = ?
            WHERE id = ? AND user_id = ?
            """,
            (next_status, order_id, user["id"])
        )

        connection.commit()

        return {
            "order_id": order_id,
            "previous_status": current_status,
            "status": next_status,
            "message": f"Order status updated to {next_status}"
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
