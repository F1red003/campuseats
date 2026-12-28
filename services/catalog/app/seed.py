"""Demo catalog data inserted once, when the catalog is empty."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem, Restaurant

SEED_CATALOG = [
    {
        "name": "Campus Grill",
        "description": "Burgers, wraps and fries.",
        "items": [
            {"name": "Classic Burger", "price_centimes": 850, "available": True},
            {"name": "Veggie Wrap", "price_centimes": 700, "available": True},
            {"name": "Fries", "price_centimes": 300, "available": True},
            {"name": "Caesar Salad", "price_centimes": 650, "available": False},
        ],
    },
    {
        "name": "Pasta Piazza",
        "description": "Fresh pasta and pizza.",
        "items": [
            {"name": "Margherita Pizza", "price_centimes": 950, "available": True},
            {"name": "Penne Arrabbiata", "price_centimes": 800, "available": True},
            {"name": "Tiramisu", "price_centimes": 450, "available": True},
        ],
    },
]


def seed_catalog(db: Session) -> None:
    """Insert the demo catalog if it is empty. Calling it again is a no-op."""
    if db.scalar(select(Restaurant.id).limit(1)) is not None:
        return
    for entry in SEED_CATALOG:
        restaurant = Restaurant(name=entry["name"], description=entry["description"])
        restaurant.items = [MenuItem(**item) for item in entry["items"]]
        db.add(restaurant)
    db.commit()
