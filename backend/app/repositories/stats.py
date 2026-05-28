from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.asset import Asset
from app.models.install_event import InstallEvent
from app.models.user import User
from app.repositories.assets import attach_counts
from app.schemas.asset import AuthorOut


def _week_start(d: date) -> date:
    """Return the Monday that starts the ISO week containing *d*."""
    return d - timedelta(days=d.weekday())


def home_totals(session: Session) -> dict[str, int]:
    cutoff = datetime.now(UTC) - timedelta(days=30)

    # Single round-trip for the three numeric aggregates using correlated subqueries.
    # SQLite-portable: no window functions or CTEs required.
    # On PostgreSQL, tag_count could also be pushed to SQL via unnest(); on SQLite
    # there is no portable JSON-array-unnest, so we keep the Python set-build below.
    asset_sub = select(func.count(Asset.id)).scalar_subquery()
    publisher_sub = select(func.count(User.id)).scalar_subquery()
    installs_sub = (
        select(func.count(InstallEvent.id))
        .where(InstallEvent.occurred_at >= cutoff)
        .scalar_subquery()
    )
    row = session.execute(select(asset_sub, publisher_sub, installs_sub)).one()
    assets, publishers, installs30 = int(row[0] or 0), int(row[1] or 0), int(row[2] or 0)

    tag_count = len(
        {t for (tags,) in session.execute(select(Asset.tags)).all() for t in (tags or [])}
    )
    return {
        "assets": assets,
        "publishers": publishers,
        "installs_30d": installs30,
        "tag_count": tag_count,
    }


def featured_assets(session: Session, limit: int = 4) -> list[Asset]:
    items = list(
        session.scalars(
            select(Asset)
            .options(selectinload(Asset.author))
            .where(Asset.featured.is_(True))
            .limit(limit)
        ).all()
    )
    attach_counts(session, items)
    return items


def recent_assets(session: Session, limit: int = 8) -> list[Asset]:
    items = list(
        session.scalars(
            select(Asset)
            .options(selectinload(Asset.author))
            .order_by(Asset.updated_at.desc())
            .limit(limit)
        ).all()
    )
    attach_counts(session, items)
    return items


def top_contributors(session: Session, limit: int = 6) -> list[dict[str, Any]]:
    rows = session.execute(
        select(
            User,
            func.count(Asset.id).label("asset_count"),
            func.coalesce(func.sum(_install_subquery_for(session)), 0).label("installs_all"),
        )
        .join(Asset, Asset.author_id == User.id)
        .group_by(User.id)
        .order_by(func.count(Asset.id).desc())
        .limit(limit)
    ).all()
    return [
        {
            "author": AuthorOut.model_validate(row[0]),
            "asset_count": int(row[1]),
            "installs_all": int(row[2]),
        }
        for row in rows
    ]


def _install_subquery_for(session: Session) -> Any:
    # Placeholder; accurate per-author counts arrive in a later phase.
    # SQLite cannot do correlated subqueries cleanly in this position; fall back to two-step.
    from sqlalchemy import literal

    return literal(0)


def _velocity_buckets(session: Session) -> list[dict[str, Any]]:
    """Return 12 weekly buckets (most-recent last), counting publish and update events per week."""
    today = datetime.now(UTC).date()
    bucket_start = _week_start(today) - timedelta(weeks=11)  # oldest of 12 weeks
    cutoff = datetime(bucket_start.year, bucket_start.month, bucket_start.day, tzinfo=UTC)

    # Scalar projection: fetch only the two datetime columns, not full ORM rows.
    # No JSON columns transferred; avoids instantiating Asset objects.
    rows = session.execute(
        select(Asset.created_at, Asset.updated_at).where(Asset.updated_at >= cutoff)
    ).all()

    # Build a dict keyed by week-start ISO string for fast lookup.
    bucket_map: dict[str, dict[str, Any]] = {}
    for i in range(12):
        ws = bucket_start + timedelta(weeks=i)
        bucket_map[ws.isoformat()] = {"week_start": ws.isoformat(), "publishes": 0, "updates": 0}

    for created_at, updated_at in rows:
        created_date = created_at.date() if hasattr(created_at, "date") else created_at
        updated_date = updated_at.date() if hasattr(updated_at, "date") else updated_at

        # Publish bucket
        ws_pub = _week_start(created_date).isoformat()
        if ws_pub in bucket_map:
            bucket_map[ws_pub]["publishes"] += 1

        # Update bucket (only if updated_at differs from created_at)
        if updated_at != created_at:
            ws_upd = _week_start(updated_date).isoformat()
            if ws_upd in bucket_map:
                bucket_map[ws_upd]["updates"] += 1

    return list(bucket_map.values())


def _activity_feed(session: Session, limit: int = 25) -> list[dict[str, Any]]:
    """Return the last *limit* asset rows projected to activity-feed shape."""
    items = list(
        session.scalars(
            select(Asset)
            .options(selectinload(Asset.author))
            .order_by(Asset.updated_at.desc())
            .limit(limit)
        ).all()
    )
    result: list[dict[str, Any]] = []
    for a in items:
        event_type = "publish" if a.updated_at == a.created_at else "update"
        result.append(
            {
                "type": event_type,
                "actor": AuthorOut.model_validate(a.author).model_dump(by_alias=True),
                "target_slug": a.slug,
                "target_title": a.title,
                "occurred_at": a.updated_at.isoformat(),
            }
        )
    return result


def dashboard_payload(session: Session) -> dict[str, Any]:
    """Assemble the full leadership dashboard payload."""
    totals = home_totals(session)
    contributors_raw = top_contributors(session, limit=10)
    most_updated = list(
        session.scalars(
            select(Asset)
            .options(selectinload(Asset.author))
            .order_by(Asset.updated_at.desc())
            .limit(10)
        ).all()
    )
    attach_counts(session, most_updated)

    contributors_out = [
        {
            "author": c["author"].model_dump(by_alias=True),
            "asset_count": c["asset_count"],
            "installs_all": c["installs_all"],
        }
        for c in contributors_raw
    ]

    top_assets_out = [
        {
            "slug": a.slug,
            "title": a.title,
            "type": a.type.value if hasattr(a.type, "value") else str(a.type),
            "installs_30d": getattr(a, "installs_30d", 0),
        }
        for a in most_updated
    ]

    return {
        "top_metrics": [
            {"key": "assets", "label": "Assets", "value": totals["assets"], "delta_pct": None},
            {
                "key": "publishers",
                "label": "Publishers",
                "value": totals["publishers"],
                "delta_pct": None,
            },
            {
                "key": "installs_30d",
                "label": "Installs (30d)",
                "value": totals["installs_30d"],
                "delta_pct": None,
            },
            {"key": "tag_count", "label": "Tags", "value": totals["tag_count"], "delta_pct": None},
        ],
        "activity": _activity_feed(session),
        "velocity": _velocity_buckets(session),
        "contributors": contributors_out,
        "top_assets": top_assets_out,
    }
