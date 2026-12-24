from fastapi import APIRouter, Depends, HTTPException

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import BaseModel, Field

from .auth import get_user_by_token

from .cart import (
    update_cart_item,
    remove_from_cart,
    clear_cart
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart Management"]
)

security = HTTPBearer(auto_error=False)


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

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
# REQUEST MODEL
# --------------------------------------------------

class UpdateQuantityRequest(BaseModel):

    quantity: int = Field(
        ge=0,
        le=20
    )


# --------------------------------------------------
# UPDATE QUANTITY
# --------------------------------------------------

@router.patch("/items/{dish_id}")
def update_item(
    dish_id: str,
    request: UpdateQuantityRequest,
    user=Depends(get_current_user)
):

    try:
        return update_cart_item(
            user=user,
            dish_id=dish_id,
            quantity=request.quantity
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# REMOVE ITEM
# --------------------------------------------------

@router.delete("/items/{dish_id}")
def remove_item(
    dish_id: str,
    user=Depends(get_current_user)
):

    try:
        return remove_from_cart(
            user=user,
            dish_id=dish_id
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# --------------------------------------------------
# CLEAR CART
# --------------------------------------------------

@router.delete("/items")
def empty_cart(
    user=Depends(get_current_user)
):

    try:
        return clear_cart(user)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )