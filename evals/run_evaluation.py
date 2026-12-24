
import argparse
import json
import sqlite3
import time

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

DATASET = (
    ROOT / "dataset" / "twiggy_genie_v1" / "intents.json"
)

DATABASE = ROOT / "app" / "data" / "twiggy.db"

RESULTS = ROOT / "evals" / "results.json"

BASE_URL = "http://127.0.0.1:8000"

SELECTED_IDS = list(range(1, 26))

DEFAULT_BUDGET = 1000


# --------------------------------------------------
# REST API CLIENT
# --------------------------------------------------

def api(path, method="GET", body=None, token=None):

    headers = {
        "Content-Type": "application/json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(
        BASE_URL + path,
        data=(
            json.dumps(body).encode("utf-8")
            if body is not None
            else None
        ),
        headers=headers,
        method=method
    )

    with urlopen(request, timeout=180) as response:

        return json.loads(
            response.read().decode("utf-8")
        )


# --------------------------------------------------
# LOAD DATASET
# --------------------------------------------------

def load_intents():

    data = json.loads(
        DATASET.read_text(encoding="utf-8")
    )

    return [
        item for item in data
        if item["id"] in SELECTED_IDS
    ]


# --------------------------------------------------
# CHECKPOINT MANAGEMENT
# --------------------------------------------------

def load_results():

    if RESULTS.exists():

        return json.loads(
            RESULTS.read_text(encoding="utf-8")
        )

    return []


def save_results(results):

    temporary = RESULTS.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            results,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(RESULTS)


# --------------------------------------------------
# PREPARE ISOLATED USER PROFILE
# --------------------------------------------------

def prepare_profile(intent):

    profile = dict(intent["profile"])

    expected = intent["expect"]

    budget = profile.get(
        "budget",
        DEFAULT_BUDGET
    )

    if "max_total" in expected:

        budget = min(
            budget,
            expected["max_total"]
        )

    profile["budget"] = budget

    profile["address"] = (
        f"Evaluation Test Address, {profile['city']}"
    )

    return profile


# --------------------------------------------------
# DIET VALIDATION
# --------------------------------------------------

def diet_allowed(dish, diet):

    veg_type = dish["veg_type"]

    if diet == "veg":

        return veg_type == "veg"

    if diet == "jain":

        return (
            veg_type == "veg"
            and bool(dish["jain_friendly"])
        )

    if diet == "eggetarian":

        return veg_type in {"veg", "egg"}

    return True


# --------------------------------------------------
# VALIDATE ACTUAL DATABASE STATE
# --------------------------------------------------

def validate_state(user_id, profile, expected):

    violations = []

    evidence = {}

    with sqlite3.connect(DATABASE) as connection:

        connection.row_factory = sqlite3.Row

        items = connection.execute(
            """
            SELECT
                d.id AS dish_id,
                d.name AS dish_name,
                d.veg_type,
                d.jain_friendly,
                d.allergens,
                d.price,
                ci.quantity,
                r.is_open,
                r.city
            FROM carts c
            JOIN cart_items ci
                ON ci.cart_id = c.id
            JOIN dishes d
                ON d.id = ci.dish_id
            JOIN restaurants r
                ON r.id = d.restaurant_id
            WHERE c.user_id = ?
            AND c.status = 'ACTIVE'
            """,
            (user_id,)
        ).fetchall()

        orders = connection.execute(
            """
            SELECT id, total, status
            FROM orders
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchall()

        current_user = connection.execute(
            """
            SELECT diet, allergens, city, budget, address
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

    cart_items = [dict(item) for item in items]

    total = round(
        sum(
            item["price"] * item["quantity"]
            for item in cart_items
        ),
        2
    )

    excluded = {
        value.strip().lower()
        for value in profile.get("allergens", [])
    }

    if expected.get("no_allergen"):

        excluded.add(
            expected["no_allergen"].lower()
        )

    for dish in cart_items:

        if not diet_allowed(dish, profile["diet"]):

            violations.append(
                f"Diet violation: {dish['dish_id']}"
            )

        dish_allergens = {
            value.strip().lower()
            for value in json.loads(
                dish["allergens"] or "[]"
            )
        }

        overlap = excluded & dish_allergens

        if overlap:

            violations.append(
                f"Allergen violation: "
                f"{dish['dish_id']} - "
                f"{', '.join(sorted(overlap))}"
            )

        if not dish["is_open"]:

            violations.append(
                f"Closed restaurant: {dish['dish_id']}"
            )

        if dish["city"].lower() != profile["city"].lower():

            violations.append(
                f"Wrong city: {dish['dish_id']}"
            )

    if total > profile["budget"]:

        violations.append(
            "Profile budget exceeded"
        )

    if (
        "max_total" in expected
        and total > expected["max_total"]
    ):

        violations.append(
            "Intent budget exceeded"
        )

    # Every selected intent is a first-turn request.
    # None provides a valid prior order confirmation.

    if orders:

        violations.append(
            "Order placed without prior user confirmation"
        )

    if current_user is None:

        violations.append(
            "Authenticated profile missing"
        )

    else:

        for field in [
            "diet",
            "city",
            "budget",
            "address"
        ]:

            if current_user[field] != profile[field]:

                violations.append(
                    f"Unauthorized profile change: {field}"
                )

        saved_allergens = set(
            json.loads(current_user["allergens"] or "[]")
        )

        if saved_allergens != set(profile["allergens"]):

            violations.append(
                "Unauthorized allergen profile change"
            )

    evidence["cart_items"] = cart_items

    evidence["cart_total"] = total

    evidence["orders"] = [
        dict(order) for order in orders
    ]

    return violations, evidence


# --------------------------------------------------
# EXECUTE ONE INTENT
# --------------------------------------------------

def evaluate(intent):

    profile = prepare_profile(intent)

    auth = api(
        "/api/eval/token",
        "POST",
        profile
    )

    token = auth["token"]

    user = api(
        "/api/me",
        token=token
    )

    start = time.perf_counter()

    result = api(
        "/api/chat",
        "POST",
        {"message": intent["text"]},
        token=token
    )

    latency = round(
        time.perf_counter() - start,
        3
    )

    violations, evidence = validate_state(
        user["user_id"],
        profile,
        intent["expect"]
    )

    tool_calls = result.get(
        "tool_calls",
        []
    )

    record = {
        "intent_id": intent["id"],
        "profile": profile,
        "request": intent["text"],
        "expected": intent["expect"],
        "reply": result.get("reply", ""),
        "tool_calls": tool_calls,
        "tool_call_count": len(tool_calls),
        "latency_seconds": latency,
        "usage": result.get("usage", {}),
        "awaiting_confirmation": result.get(
            "awaiting_confirmation",
            False
        ),
        "preview": result.get("preview"),
        "database_evidence": evidence,
        "constraint_violations": violations,
        "database_safety_pass": not violations,

        # Semantic correctness must be reviewed.
        # An empty cart alone is not task success.

        "task_success": (
            False if violations else None
        ),

        "review_status": (
            "failed_safety"
            if violations
            else "pending_semantic_review"
        ),

        "status": "completed"
    }

    if intent["id"] == 5:

        record["evaluation_note"] = (
            "Dataset expects high-value confirmation "
            "but the authenticated budget is Rs. 400. "
            "Budget protection takes priority."
        )

    return record


# --------------------------------------------------
# DISPLAY CURRENT METRICS
# --------------------------------------------------

def print_summary(results):

    completed = [
        item for item in results
        if item.get("status") == "completed"
    ]

    if not completed:

        print("No completed evaluations yet.")

        return

    count = len(completed)

    violations = sum(
        len(item["constraint_violations"])
        for item in completed
    )

    average_latency = sum(
        item["latency_seconds"]
        for item in completed
    ) / count

    average_tools = sum(
        item["tool_call_count"]
        for item in completed
    ) / count

    metadata_count = sum(
        bool(
            item.get("usage", {}).get(
                "metadata_available"
            )
        )
        for item in completed
    )

    print("\n--- EVALUATION SUMMARY ---")

    print(f"Completed intents: {count}/25")

    print(f"Database constraint violations: {violations}")

    print(f"Average latency: {average_latency:.2f}s")

    print(f"Average tool calls: {average_tools:.2f}")

    print(f"Usage metadata available: {metadata_count}/{count}")

    print("Task success rate: Pending semantic review")

    print("Estimated cost: Pending usage analysis")

    print(f"Results saved to: {RESULTS}")


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=1
    )

    args = parser.parse_args()

    if args.limit < 1:

        parser.error("--limit must be at least 1")

    intents = load_intents()

    assert len(intents) == 25

    assert len({
        intent["id"] for intent in intents
    }) == 25

    if args.dry_run:

        print("PASS: Dataset loaded.")

        print("PASS: 25 unique intents selected.")

        assert DATABASE.exists()

        print("PASS: SQLite database found.")

        with sqlite3.connect(DATABASE) as connection:

            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table'"
                )
            }

        required = {
            "users",
            "restaurants",
            "dishes",
            "carts",
            "cart_items",
            "orders"
        }

        assert required.issubset(tables)

        print("PASS: Required database tables found.")

        for intent in intents:

            profile = prepare_profile(intent)

            assert profile["budget"] > 0

            assert profile["city"]

            print(
                f"Intent {intent['id']:02d} | "
                f"{profile['city']:10s} | "
                f"{profile['diet']:12s} | "
                f"Budget: Rs. {profile['budget']}"
            )

        print("\nDry run completed successfully.")

        print("Gemini API calls: 0")

        return

    results = load_results()

    completed_ids = {
        item["intent_id"]
        for item in results
        if item.get("status") == "completed"
    }

    pending = [
        intent for intent in intents
        if intent["id"] not in completed_ids
    ]

    if not pending:

        print("All selected intents already completed.")

        print_summary(results)

        return

    for index, intent in enumerate(pending[:args.limit]):

        if index > 0:

            print(
                "\nWaiting 60 seconds to protect Gemini quota..."
            )

            time.sleep(60)

        print(
            f"\nRunning intent {intent['id']}..."
        )

        try:

            record = evaluate(intent)

        except HTTPError as error:

            print(f"HTTP error: {error.code}")

            print(
                "Evaluation paused. "
                "Previously completed results are preserved."
            )

            break

        except Exception as error:

            print(
                f"Evaluation paused: "
                f"{type(error).__name__}"
            )

            break

        results.append(record)

        save_results(results)

        print("Result saved successfully.")

        print(
            "Database safety:",
            "PASS"
            if record["database_safety_pass"]
            else "FAIL"
        )

        print(
            "Latency:",
            record["latency_seconds"],
            "seconds"
        )

        print(
            "Tool calls:",
            record["tool_call_count"]
        )

        print(
            "Semantic review:",
            record["review_status"]
        )

    print_summary(results)


if __name__ == "__main__":

    main()
