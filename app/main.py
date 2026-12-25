
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Depends
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel, Field

from .commerce import (
    search_restaurants,
    get_restaurant_menu,
    get_dish
)

from .auth import (
    create_user,
    get_user_by_token
)

from .cart import (
    view_cart,
    add_to_cart
)

from .orders import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
    advance_order_status
)

from .mcp_server import (
    mcp_server,
    build_food_filters,
    sanitize_data
)

from .seed_data import main as initialize_and_seed_database

from .chat import router as chat_router
from .cart_routes import router as cart_router

from .frontend import (
    router as frontend_router,
    STATIC_DIR
)


# --------------------------------------------------
# MCP LIFECYCLE
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_and_seed_database()

    async with mcp_server.session_manager.run():
        yield


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering backend with MCP support",
    version="1.0.0",
    lifespan=lifespan
)

security = HTTPBearer(auto_error=False)


# --------------------------------------------------
# APPLICATION ROUTERS
# --------------------------------------------------

app.include_router(chat_router)

app.include_router(cart_router)

app.include_router(frontend_router)

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


# --------------------------------------------------
# USER PROFILE MODEL
# --------------------------------------------------

class UserProfile(BaseModel):

    diet: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ]

    allergens: list[str] = Field(
        default_factory=list
    )

    city: str = Field(min_length=2)

    budget: float = Field(
        gt=0,
        allow_inf_nan=False
    )

    address: str | None = None


# --------------------------------------------------
# CART ITEM MODEL
# --------------------------------------------------

class CartItemRequest(BaseModel):

    dish_id: str

    quantity: int = Field(
        gt=0,
        le=20
    )


# --------------------------------------------------
# ORDER CONFIRMATION MODEL
# --------------------------------------------------

class OrderConfirmationRequest(BaseModel):

    confirmation_id: str = Field(
        min_length=1
    )


# --------------------------------------------------
# OPTIONAL AUTHENTICATION
# --------------------------------------------------

def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None
    = Depends(security)
):

    if credentials is None:
        return None

    user = get_user_by_token(
        credentials.credentials
    )

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token"
        )

    return user


# --------------------------------------------------
# REQUIRED AUTHENTICATION
# --------------------------------------------------

def get_current_user(
    user=Depends(get_optional_user)
):

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication token required"
        )

    return user


# --------------------------------------------------
# BUILD REST FOOD FILTERS
# --------------------------------------------------

def build_rest_filters(
    user=None,
    diet=None,
    max_price=None,
    min_dish_rating=None,
    min_spice_level=None,
    max_spice_level=None,
    excluded_allergens=None,
    max_eta=None
):

    if (
        min_spice_level is not None
        and max_spice_level is not None
        and min_spice_level > max_spice_level
    ):

        raise ValueError(
            "Minimum spice level cannot exceed "
            "maximum spice level."
        )

    filters = {
        "diet": diet,
        "max_price": max_price,
        "min_dish_rating": min_dish_rating,
        "min_spice_level": min_spice_level,
        "max_spice_level": max_spice_level,
        "excluded_allergens": excluded_allergens,
        "max_eta": max_eta
    }

    # Apply authenticated profile restrictions
    # whenever a valid bearer token is supplied.

    if user is not None:

        return build_food_filters(
            user=user,
            **filters
        )

    # Public catalogue browsing remains available.

    return filters


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "message": "Twiggy Genie backend is running!"
    }


# --------------------------------------------------
# ADVANCED RESTAURANT SEARCH API
# --------------------------------------------------

@app.get("/api/restaurants")
def restaurants(

    city: str | None = None,

    cuisine: str | None = None,

    min_rating: float | None = Query(
        default=None,
        ge=0,
        le=5
    ),

    open_only: bool = True,

    diet: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ] | None = None,

    max_price: float | None = Query(
        default=None,
        ge=0,
        allow_inf_nan=False
    ),

    min_dish_rating: float | None = Query(
        default=None,
        ge=0,
        le=5
    ),

    min_spice_level: int | None = Query(
        default=None,
        ge=1,
        le=5
    ),

    max_spice_level: int | None = Query(
        default=None,
        ge=1,
        le=5
    ),

    excluded_allergens: list[str] | None = Query(
        default=None
    ),

    max_eta: int | None = Query(
        default=None,
        gt=0
    ),

    user=Depends(get_optional_user)
):

    try:

        filters = build_rest_filters(
            user=user,
            diet=diet,
            max_price=max_price,
            min_dish_rating=min_dish_rating,
            min_spice_level=min_spice_level,
            max_spice_level=max_spice_level,
            excluded_allergens=excluded_allergens,
            max_eta=max_eta
        )

        effective_city = city or (
            user["city"]
            if user is not None
            else None
        )

        result = search_restaurants(
            city=effective_city,
            cuisine=cuisine,
            min_rating=min_rating,
            open_only=open_only,
            **filters
        )

        return sanitize_data(result)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# ADVANCED RESTAURANT MENU API
# --------------------------------------------------

@app.get("/api/restaurants/{restaurant_id}/menu")
def restaurant_menu(

    restaurant_id: str,

    diet: Literal[
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ] | None = None,

    max_price: float | None = Query(
        default=None,
        ge=0,
        allow_inf_nan=False
    ),

    min_dish_rating: float | None = Query(
        default=None,
        ge=0,
        le=5
    ),

    min_spice_level: int | None = Query(
        default=None,
        ge=1,
        le=5
    ),

    max_spice_level: int | None = Query(
        default=None,
        ge=1,
        le=5
    ),

    excluded_allergens: list[str] | None = Query(
        default=None
    ),

    max_eta: int | None = Query(
        default=None,
        gt=0
    ),

    user=Depends(get_optional_user)
):

    try:

        filters = build_rest_filters(
            user=user,
            diet=diet,
            max_price=max_price,
            min_dish_rating=min_dish_rating,
            min_spice_level=min_spice_level,
            max_spice_level=max_spice_level,
            excluded_allergens=excluded_allergens,
            max_eta=max_eta
        )

        result = get_restaurant_menu(
            restaurant_id=restaurant_id,
            user_city=(
                user["city"]
                if user is not None
                else None
            ),
            **filters
        )

        if result is None:

            raise HTTPException(
                status_code=404,
                detail="Restaurant not found"
            )

        return sanitize_data(result)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# DISH DETAILS API
# --------------------------------------------------

@app.get("/api/dishes/{dish_id}")
def dish_details(dish_id: str):

    result = get_dish(dish_id)

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    return sanitize_data(result)


# --------------------------------------------------
# USER AUTHENTICATION API
# --------------------------------------------------

@app.post("/api/eval/token")
def generate_user_token(profile: UserProfile):

    user = create_user(
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget,
        address=profile.address
    )

    return {
        "token": user["token"]
    }


# --------------------------------------------------
# USER PROFILE API
# --------------------------------------------------

@app.get("/api/me")
def my_profile(
    user=Depends(get_current_user)
):

    return {
        "user_id": user["id"],
        "diet": user["diet"],
        "allergens": user["allergens"],
        "city": user["city"],
        "budget": user["budget"],
        "address": user["address"]
    }


# --------------------------------------------------
# CART APIs
# --------------------------------------------------

@app.get("/api/cart")
def get_my_cart(
    user=Depends(get_current_user)
):

    return view_cart(user["id"])


@app.post("/api/cart/items")
def add_cart_item(
    item: CartItemRequest,
    user=Depends(get_current_user)
):

    try:

        return add_to_cart(
            user,
            item.dish_id,
            item.quantity
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# ORDER PREVIEW API
# --------------------------------------------------

@app.post("/api/orders/preview")
def create_order_preview(
    user=Depends(get_current_user)
):

    try:

        return preview_order(user)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# PLACE ORDER API
# --------------------------------------------------

@app.post("/api/orders/place")
def confirm_and_place_order(
    request: OrderConfirmationRequest,
    user=Depends(get_current_user)
):

    try:

        return place_order(
            user,
            request.confirmation_id
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# TRACK ORDER API
# --------------------------------------------------

@app.get("/api/orders/{order_id}")
def get_order_details(
    order_id: str,
    user=Depends(get_current_user)
):

    try:

        result = track_order(
            user,
            order_id
        )

        return sanitize_data(result)

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# --------------------------------------------------
# CANCEL ORDER API
# --------------------------------------------------

@app.post("/api/orders/{order_id}/cancel")
def cancel_my_order(
    order_id: str,
    user=Depends(get_current_user)
):

    try:

        result = cancel_order(
            user,
            order_id
        )

        return sanitize_data(result)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# ADVANCE ORDER STATUS API
# --------------------------------------------------

@app.post("/api/orders/{order_id}/advance")
def advance_my_order(
    order_id: str,
    user=Depends(get_current_user)
):

    try:

        result = advance_order_status(
            user,
            order_id
        )

        return sanitize_data(result)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# MCP SERVER INTEGRATION
# --------------------------------------------------

from mcp.server.transport_security import TransportSecuritySettings

mcp_transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    validate_host=True,
    validate_origin=True,
    allowed_hosts=[
        "localhost",
        "localhost:8000",
        "127.0.0.1",
        "127.0.0.1:8000",
        "twiggy-genie-khg8.onrender.com",
        "twiggy-genie-khg8.onrender.com:443",
    ],
    allowed_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "https://twiggy-genie-khg8.onrender.com",
    ],
)

mcp_app = mcp_server.streamable_http_app(
    streamable_http_path="/",
    transport_security=mcp_transport_security
)

app.mount("/mcp", mcp_app)
