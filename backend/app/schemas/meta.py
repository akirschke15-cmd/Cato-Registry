from pydantic import BaseModel

from app.models.enums import AssetType, Category


class TypeOut(BaseModel):
    key: AssetType
    label: str
    mono: str
    cat: Category
    accent: str


class CategoryOut(BaseModel):
    key: Category
    label: str
    desc: str


class TagOut(BaseModel):
    tag: str
    count: int
