"""HTTP client for the catalog service: the only source of menu items and prices."""

import os

import httpx
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, ValidationError

MAX_PRICE_CENTIMES = 100_000_000


class CatalogItem(BaseModel):
    """One menu item as returned by catalog's GET /restaurants/{id}/menu."""

    model_config = ConfigDict(extra="ignore")

    id: StrictInt = Field(gt=0)
    name: StrictStr = Field(min_length=1, max_length=100)
    price_centimes: StrictInt = Field(ge=0, le=MAX_PRICE_CENTIMES)
    available: StrictBool


class CatalogUnavailable(Exception):
    """Catalog could not be reached or returned a response that breaks the contract."""


class CatalogNotFound(Exception):
    """Catalog has no restaurant with the requested id."""


def base_url() -> str:
    return os.environ.get("CATALOG_URL", "http://catalog:8002").rstrip("/")


def fetch_menu(
    restaurant_id: int, transport: httpx.BaseTransport | None = None
) -> list[CatalogItem]:
    url = f"{base_url()}/restaurants/{restaurant_id}/menu"
    try:
        with httpx.Client(transport=transport, timeout=5.0) as client:
            response = client.get(url)
    except httpx.HTTPError as exc:
        raise CatalogUnavailable("Catalog is unavailable.") from exc

    if response.status_code == 404:
        raise CatalogNotFound
    if response.status_code != 200:
        raise CatalogUnavailable("Catalog is unavailable.")

    try:
        payload = response.json()
        if not isinstance(payload, list):
            raise ValueError("catalog menu must be a list")
        return [CatalogItem.model_validate(item) for item in payload]
    except (ValueError, ValidationError) as exc:
        raise CatalogUnavailable("Catalog returned an invalid menu.") from exc
