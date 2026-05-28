from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.asset import Asset
from app.models.enums import AssetType, Category
from app.models.install_event import InstallEvent
from app.models.user import User
from app.schemas.asset import AssetCreate, AssetUpdate

SortKey = Literal["relevance", "newest", "installs", "updated"]


@dataclass
class AssetFilter:
    query: str | None = None
    category: Category | None = None
    types: list[AssetType] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    author_handle: str | None = None
    sort: SortKey = "relevance"
    limit: int = 24
    offset: int = 0


def attach_counts(session: Session, assets: list[Asset]) -> None:
    """Attach installs_30d and installs_all onto each asset in-place.

    Single round-trip: one GROUP BY query returns both the 30-day count and the
    all-time count per asset using a conditional COUNT. SQLite supports case()
    and count(), so this works in both dev and production.
    """
    if not assets:
        return
    cutoff = datetime.now(UTC) - timedelta(days=30)
    ids = [a.id for a in assets]
    rows = session.execute(
        select(
            InstallEvent.asset_id,
            func.count(case((InstallEvent.occurred_at >= cutoff, 1))).label("c30"),
            func.count().label("c_all"),
        )
        .where(InstallEvent.asset_id.in_(ids))
        .group_by(InstallEvent.asset_id)
    ).all()
    counts: dict[Any, tuple[int, int]] = {row[0]: (int(row[1]), int(row[2])) for row in rows}
    for a in assets:
        c30, c_all = counts.get(a.id, (0, 0))
        a.installs_30d = c30  # type: ignore[attr-defined]
        a.installs_all = c_all  # type: ignore[attr-defined]


def slugify(value: str) -> str:
    return "".join(c.lower() if c.isalnum() else "-" for c in value.strip()).strip("-")


def create_asset(session: Session, *, author: User, payload: AssetCreate) -> Asset:
    slug = slugify(payload.name)
    a = Asset(
        slug=slug,
        name=payload.name,
        title=payload.title,
        summary=payload.summary,
        description_markdown=payload.description_markdown,
        category=payload.category,
        type=payload.type,
        tags=payload.tags,
        author_id=author.id,
        version=payload.version,
        license=payload.license,
        language=payload.language,
        github=payload.github,
        source=payload.source,
        size="",
        install=payload.install,
        sparkline=[0] * 12,
        featured=False,
    )
    session.add(a)
    try:
        session.commit()
    except IntegrityError as e:
        session.rollback()
        raise ValueError("slug_taken") from e
    session.refresh(a)
    attach_counts(session, [a])
    return a


def update_asset(session: Session, asset: Asset, payload: AssetUpdate) -> Asset:
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(asset, k, v)
    session.commit()
    session.refresh(asset)
    attach_counts(session, [asset])
    return asset


def delete_asset(session: Session, asset: Asset) -> None:
    session.delete(asset)
    session.commit()


def list_assets(session: Session, f: AssetFilter) -> tuple[list[Asset], int]:
    stmt = select(Asset).options(selectinload(Asset.author))
    if f.category is not None:
        stmt = stmt.where(Asset.category == f.category)
    if f.types:
        stmt = stmt.where(Asset.type.in_(f.types))
    if f.author_handle:
        stmt = stmt.join(Asset.author).where(User.handle == f.author_handle)
    if f.tags:
        # JSON contains-any: emulate portably by filtering after fetch when DB is sqlite.
        # For Postgres prod, this can be optimized; correctness > performance for v1.
        pass
    if f.query:
        like = f"%{f.query.lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(Asset.title).like(like),
                func.lower(Asset.name).like(like),
                func.lower(Asset.summary).like(like),
                func.lower(Asset.type).like(like),
            )
        )

    if f.sort == "newest" or f.sort == "updated":
        stmt = stmt.order_by(Asset.updated_at.desc())

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = int(session.scalar(total_stmt) or 0)

    items = list(session.scalars(stmt.limit(f.limit).offset(f.offset)).all())

    if f.tags:
        items = [a for a in items if any(t in a.tags for t in f.tags)]
        total = len(items)

    attach_counts(session, items)

    if f.sort == "installs":
        items.sort(key=lambda a: a.installs_30d, reverse=True)  # type: ignore[attr-defined]

    return items, total


def get_asset_by_slug(session: Session, slug: str) -> Asset | None:
    a = session.scalar(select(Asset).options(selectinload(Asset.author)).where(Asset.slug == slug))
    if a is None:
        return None
    attach_counts(session, [a])
    return a
