"""HTTP routes for the order service under the /orders noun."""

from datetime import datetime

from fastapi import APIRouter, Depends, Header, Path, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog import CatalogItem, CatalogNotFound, CatalogUnavailable, fetch_menu
from app.db import get_db
from app.errors import ApiError
from app.models import Order, OrderItem

router = APIRouter(prefix="/orders", tags=["orders"])

MAX_ID = 2_147_483_647
MAX_QUANTITY = 50
MAX_LINES = 50
ORDER_STATUSES = ("CREATED",)


class OrderItemIn(BaseModel):
    menu_item_id: int = Field(gt=0, le=MAX_ID, strict=True)
    quantity: int = Field(ge=1, le=MAX_QUANTITY, strict=True)


class OrderIn(BaseModel):
    restaurant_id: int = Field(gt=0, le=MAX_ID, strict=True)
    items: list[OrderItemIn] = Field(min_length=1, max_length=MAX_LINES)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    menu_item_id: int
    name: str
    unit_price_centimes: int
    quantity: int
    line_total_centimes: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    restaurant_id: int
    status: str
    total_centimes: int
    created_at: datetime
    items: list[OrderItemOut]


def require_user_id(x_user_id: str | None = Header(default=None)) -> int:
    """Read the user id set by the gateway. Services never decode JWTs themselves."""
    if x_user_id is None:
        raise ApiError(401, "UNAUTHORIZED", "Missing X-User-Id header.")
    try:
        user_id = int(x_user_id)
    except ValueError as exc:
        raise ApiError(401, "UNAUTHORIZED", "Invalid X-User-Id header.") from exc
    if user_id <= 0:
        raise ApiError(401, "UNAUTHORIZED", "Invalid X-User-Id header.")
    return user_id


@router.post(
    "",
    status_code=201,
    response_model=OrderOut,
    summary="Create an order",
    description=(
        "Creates an order for the authenticated user. Item names and prices are read from "
        "catalog over REST; any price or total sent by the client is ignored. Returns 404 "
        "RESTAURANT_NOT_FOUND or MENU_ITEM_NOT_FOUND, 409 ITEM_UNAVAILABLE, 503 "
        "CATALOG_UNAVAILABLE, and 422 VALIDATION_ERROR for invalid quantities or carts."
    ),
)
def create_order(
    body: OrderIn,
    request: Request,
    user_id: int = Depends(require_user_id),
    db: Session = Depends(get_db),
) -> Order:
    quantities: dict[int, int] = {}
    for requested in body.items:
        quantities[requested.menu_item_id] = (
            quantities.get(requested.menu_item_id, 0) + requested.quantity
        )
    for menu_item_id, quantity in quantities.items():
        if quantity > MAX_QUANTITY:
            raise ApiError(
                422,
                "VALIDATION_ERROR",
                f"body.items: total quantity for menu item {menu_item_id} must be at most "
                f"{MAX_QUANTITY}.",
            )

    try:
        menu = fetch_menu(body.restaurant_id, transport=request.app.state.catalog_transport)
    except CatalogNotFound as exc:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", "Restaurant not found.") from exc
    except CatalogUnavailable as exc:
        raise ApiError(503, "CATALOG_UNAVAILABLE", "Catalog service is unavailable.") from exc

    menu_by_id: dict[int, CatalogItem] = {item.id: item for item in menu}
    lines: list[OrderItem] = []
    total_centimes = 0
    for menu_item_id, quantity in quantities.items():
        item = menu_by_id.get(menu_item_id)
        if item is None:
            raise ApiError(
                404,
                "MENU_ITEM_NOT_FOUND",
                f"Menu item {menu_item_id} is not on this restaurant's menu.",
            )
        if not item.available:
            raise ApiError(
                409,
                "ITEM_UNAVAILABLE",
                f"Menu item {menu_item_id} is not available.",
            )
        line_total = item.price_centimes * quantity
        total_centimes += line_total
        lines.append(
            OrderItem(
                menu_item_id=item.id,
                name=item.name,
                unit_price_centimes=item.price_centimes,
                quantity=quantity,
                line_total_centimes=line_total,
            )
        )

    order = Order(
        user_id=user_id,
        restaurant_id=body.restaurant_id,
        status=ORDER_STATUSES[0],
        total_centimes=total_centimes,
        items=lines,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get(
    "",
    response_model=list[OrderOut],
    summary="List my orders",
    description=(
        "Returns the authenticated user's orders, newest first, with their items and "
        "status. Orders are read from order_db snapshots; catalog is not called."
    ),
)
def list_orders(
    user_id: int = Depends(require_user_id),
    db: Session = Depends(get_db),
) -> list[Order]:
    query = select(Order).where(Order.user_id == user_id).order_by(Order.id.desc())
    return list(db.scalars(query))


@router.get(
    "/{order_id}",
    response_model=OrderOut,
    summary="Get one of my orders",
    description=(
        "Returns one order with its items and status if it belongs to the authenticated "
        "user. Unknown orders and other users' orders return 404 ORDER_NOT_FOUND."
    ),
)
def get_order(
    order_id: int = Path(gt=0, le=MAX_ID),
    user_id: int = Depends(require_user_id),
    db: Session = Depends(get_db),
) -> Order:
    order = db.get(Order, order_id)
    if order is None or order.user_id != user_id:
        raise ApiError(404, "ORDER_NOT_FOUND", "Order not found.")
    return order
