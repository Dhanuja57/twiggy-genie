
import json
import math

from .database import get_connection


# --------------------------------------------------
# CITY REFERENCE COORDINATES
# --------------------------------------------------

CITY_COORDINATES = {
    "chennai": (13.0827, 80.2707),
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "pune": (18.5204, 73.8567)
}

AVERAGE_DELIVERY_SPEED_KMH = 20

HANDLING_TIME_MINUTES = 5


# --------------------------------------------------
# DISTANCE CALCULATION
# --------------------------------------------------

def calculate_distance(lat1, lng1, lat2, lng2):
    """Calculate straight-line distance in kilometers."""

    earth_radius = 6371

    lat1 = math.radians(float(lat1))
    lng1 = math.radians(float(lng1))

    lat2 = math.radians(float(lat2))
    lng2 = math.radians(float(lng2))

    delta_lat = lat2 - lat1
    delta_lng = lng2 - lng1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lng / 2) ** 2
    )

    a = max(0, min(1, a))

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    return round(earth_radius * c, 2)


# --------------------------------------------------
# DELIVERY ESTIMATION
# --------------------------------------------------

def estimate_delivery_time(
    prep_minutes,
    distance_km
):
    """Estimate preparation plus delivery time."""

    travel_minutes = (
        distance_km
        / AVERAGE_DELIVERY_SPEED_KMH
    ) * 60

    total_minutes = (
        prep_minutes
        + travel_minutes
        + HANDLING_TIME_MINUTES
    )

    return math.ceil(total_minutes)


# --------------------------------------------------
# RESTAURANT DISTANCE
# --------------------------------------------------

def get_restaurant_distance(
    restaurant,
    user_city=None,
    user_lat=None,
    user_lng=None
):

    if (user_lat is None) != (user_lng is None):
        raise ValueError(
            "Both latitude and longitude are required."
        )

    if user_lat is None:

        city = user_city or restaurant["city"]

        coordinates = CITY_COORDINATES.get(
            city.strip().lower()
        )

        if coordinates is None:
            return None

        user_lat, user_lng = coordinates

    user_lat = float(user_lat)
    user_lng = float(user_lng)

    if not (
        -90 <= user_lat <= 90
        and -180 <= user_lng <= 180
    ):
        raise ValueError("Invalid location coordinates.")

    return calculate_distance(
        user_lat,
        user_lng,
        restaurant["lat"],
        restaurant["lng"]
    )


# --------------------------------------------------
# ALLERGEN PARSING
# --------------------------------------------------

def parse_allergens(value):

    if not value:
        return []

    if isinstance(value, list):
        return value

    return json.loads(value)


# --------------------------------------------------
# DIET FILTER
# --------------------------------------------------

def matches_diet(dish, diet):

    if not diet:
        return True

    diet = diet.strip().lower()

    veg_type = dish["veg_type"].lower()

    if diet == "veg":

        return veg_type == "veg"

    if diet == "jain":

        return (
            veg_type == "veg"
            and bool(dish["jain_friendly"])
        )

    if diet == "eggetarian":

        return veg_type in ("veg", "egg")

    if diet == "nonveg":

        return True

    raise ValueError("Invalid diet preference.")


# --------------------------------------------------
# ALLERGEN FILTER
# --------------------------------------------------

def matches_allergens(dish, excluded_allergens):

    if not excluded_allergens:
        return True

    dish_allergens = {
        str(item).strip().lower()
        for item in parse_allergens(
            dish["allergens"]
        )
    }

    restricted_allergens = {
        str(item).strip().lower()
        for item in excluded_allergens
    }

    return not bool(
        dish_allergens.intersection(
            restricted_allergens
        )
    )


# --------------------------------------------------
# COMMON DISH FILTER
# --------------------------------------------------

def matches_dish_filters(
    dish,
    diet=None,
    max_price=None,
    min_dish_rating=None,
    min_spice_level=None,
    max_spice_level=None,
    excluded_allergens=None,
    max_eta=None
):

    if not matches_diet(dish, diet):
        return False

    if not matches_allergens(
        dish,
        excluded_allergens
    ):
        return False

    if max_price is not None:

        if dish["price"] > max_price:
            return False

    if min_dish_rating is not None:

        if dish["rating"] < min_dish_rating:
            return False

    if min_spice_level is not None:

        if dish["spice_level"] < min_spice_level:
            return False

    if max_spice_level is not None:

        if dish["spice_level"] > max_spice_level:
            return False

    if max_eta is not None:

        eta = dish.get("estimated_delivery_minutes")

        if eta is None or eta > max_eta:
            return False

    return True


# --------------------------------------------------
# SEARCH RESTAURANTS
# --------------------------------------------------

def search_restaurants(
    city=None,
    cuisine=None,
    min_rating=None,
    open_only=False,
    diet=None,
    max_price=None,
    min_dish_rating=None,
    min_spice_level=None,
    max_spice_level=None,
    excluded_allergens=None,
    max_eta=None,
    user_lat=None,
    user_lng=None
):
    """Search restaurants with optional food filters."""

    connection = get_connection()

    try:

        query = """
            SELECT *
            FROM restaurants
            WHERE 1 = 1
        """

        params = []

        if city:

            query += " AND LOWER(city) = LOWER(?)"

            params.append(city)

        if cuisine:

            query += " AND LOWER(cuisine) LIKE LOWER(?)"

            params.append(f"%{cuisine}%")

        if min_rating is not None:

            query += " AND rating >= ?"

            params.append(min_rating)

        if open_only:

            query += " AND is_open = 1"

        query += " ORDER BY rating DESC"

        rows = connection.execute(
            query,
            params
        ).fetchall()

        restaurants = [
            dict(row)
            for row in rows
        ]

    finally:

        connection.close()

    results = []

    dish_filters_requested = (
        any(
            value is not None
            for value in [
                diet,
                max_price,
                min_dish_rating,
                min_spice_level,
                max_spice_level,
                max_eta
            ]
        )
        or bool(excluded_allergens)
    )

    for restaurant in restaurants:

        distance = get_restaurant_distance(
            restaurant,
            user_city=city,
            user_lat=user_lat,
            user_lng=user_lng
        )

        restaurant["distance_km"] = distance

        if dish_filters_requested:

            menu = get_restaurant_menu(
                restaurant_id=restaurant["id"],
                diet=diet,
                max_price=max_price,
                min_dish_rating=min_dish_rating,
                min_spice_level=min_spice_level,
                max_spice_level=max_spice_level,
                excluded_allergens=excluded_allergens,
                max_eta=max_eta,
                user_city=city,
                user_lat=user_lat,
                user_lng=user_lng
            )

            if not menu or not menu["dishes"]:
                continue

            restaurant["matching_dish_count"] = len(
                menu["dishes"]
            )

            restaurant["minimum_matching_price"] = min(
                dish["price"]
                for dish in menu["dishes"]
            )

            available_etas = [
                dish["estimated_delivery_minutes"]
                for dish in menu["dishes"]
                if dish["estimated_delivery_minutes"]
                is not None
            ]

            restaurant["minimum_eta_minutes"] = (
                min(available_etas)
                if available_etas
                else None
            )

        results.append(restaurant)

    return results


# --------------------------------------------------
# GET RESTAURANT MENU
# --------------------------------------------------

def get_restaurant_menu(
    restaurant_id,
    diet=None,
    max_price=None,
    min_dish_rating=None,
    min_spice_level=None,
    max_spice_level=None,
    excluded_allergens=None,
    max_eta=None,
    user_city=None,
    user_lat=None,
    user_lng=None
):
    """Get restaurant dishes with optional filters."""

    connection = get_connection()

    try:

        restaurant = connection.execute(
            """
            SELECT *
            FROM restaurants
            WHERE id = ?
            """,
            (restaurant_id,)
        ).fetchone()

        if restaurant is None:
            return None

        dishes = connection.execute(
            """
            SELECT *
            FROM dishes
            WHERE restaurant_id = ?
            ORDER BY name
            """,
            (restaurant_id,)
        ).fetchall()

    finally:

        connection.close()

    result = dict(restaurant)

    distance = get_restaurant_distance(
        result,
        user_city=user_city,
        user_lat=user_lat,
        user_lng=user_lng
    )

    result["distance_km"] = distance

    result["dishes"] = []

    for dish in dishes:

        item = dict(dish)

        item["allergens"] = parse_allergens(
            item["allergens"]
        )

        item["distance_km"] = distance

        item["estimated_delivery_minutes"] = (
            estimate_delivery_time(
                item["prep_minutes"],
                distance
            )
            if distance is not None
            else None
        )

        if matches_dish_filters(
            dish=item,
            diet=diet,
            max_price=max_price,
            min_dish_rating=min_dish_rating,
            min_spice_level=min_spice_level,
            max_spice_level=max_spice_level,
            excluded_allergens=excluded_allergens,
            max_eta=max_eta
        ):

            result["dishes"].append(item)

    result["matching_dish_count"] = len(
        result["dishes"]
    )

    return result


# --------------------------------------------------
# GET INDIVIDUAL DISH
# --------------------------------------------------

def get_dish(dish_id):
    """Get one dish using its original dataset ID."""

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT *
            FROM dishes
            WHERE id = ?
            """,
            (dish_id,)
        ).fetchone()

    finally:

        connection.close()

    if row is None:
        return None

    dish = dict(row)

    dish["allergens"] = parse_allergens(
        dish["allergens"]
    )

    return dish
