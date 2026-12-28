"""HTTP routes for the catalog service under the /restaurants noun."""

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import MenuItem, Restaurant

router = APIRouter(prefix="/restaurants", tags=["restaurants"])

MAX_ID = 2_147_483_647


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str


class MenuItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_centimes: int
    available: bool


@router.get(
    "",
    response_model=list[RestaurantOut],
    summary="List restaurants",
    description="Returns every restaurant in the catalog, ordered by id.",
)
def list_restaurants(db: Session = Depends(get_db)) -> list[Restaurant]:
    return list(db.scalars(select(Restaurant).order_by(Restaurant.id)))


@router.get(
    "/{restaurant_id}/menu",
    response_model=list[MenuItemOut],
    summary="Get a restaurant's menu",
    description=(
        "Returns every menu item of a restaurant, including unavailable items "
        "with available=false. Returns 404 RESTAURANT_NOT_FOUND for an unknown restaurant id."
    ),
)
def get_menu(
    restaurant_id: int = Path(gt=0, le=MAX_ID), db: Session = Depends(get_db)
) -> list[MenuItem]:
    if db.get(Restaurant, restaurant_id) is None:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found.")
    items = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id)
    return list(db.scalars(items))
