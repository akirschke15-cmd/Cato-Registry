"""Pydantic schemas for User response serialization."""

from uuid import UUID

from pydantic import BaseModel

from app.models.user import UserRole


class UserResponse(BaseModel):
    id: UUID
    email: str
    name: str
    role: UserRole
    sso_id: str

    model_config = {"from_attributes": True}


class CurrentUserResponse(BaseModel):
    data: UserResponse
