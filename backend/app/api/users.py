"""User route handlers.

Endpoints:
    GET /users/me  – return current authenticated user from JWT
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=dict)
async def get_me(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Return the current user's identity from the validated JWT payload."""
    return {
        "data": {
            "id": current_user["sub"],
            "sso_id": current_user["sso_id"],
            "email": current_user["email"],
            "name": current_user["name"],
            "role": current_user["role"],
        }
    }
