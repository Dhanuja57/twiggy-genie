
import secrets
import uuid
import json

from .database import get_connection


def create_user(diet, allergens, city, budget, address=None):
    user_id = str(uuid.uuid4())
    token = secrets.token_urlsafe(32)

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users
            (id, token, diet, allergens, city, budget, address)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                token,
                diet,
                json.dumps(allergens),
                city,
                budget,
                address
            )
        )

        connection.commit()

        return {
            "user_id": user_id,
            "token": token
        }

    finally:
        connection.close()


def get_user_by_token(token):
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT * FROM users WHERE token = ?",
            (token,)
        ).fetchone()

        if row is None:
            return None

        user = dict(row)
        user["allergens"] = json.loads(user["allergens"])

        return user

    finally:
        connection.close()
