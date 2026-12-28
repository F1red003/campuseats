"""HTTP routes for the order service under the /orders noun."""

from fastapi import APIRouter

router = APIRouter(prefix="/orders", tags=["orders"])
