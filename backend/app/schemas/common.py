"""Shared Pydantic schema primitives reused across multiple schema modules."""

from pydantic import BaseModel


class PaginationMeta(BaseModel):
    total: int
    page: int
    limit: int
