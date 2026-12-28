"""HTTP routes for the catalog service under the /restaurants noun."""

from fastapi import APIRouter

router = APIRouter(prefix="/restaurants", tags=["restaurants"])
