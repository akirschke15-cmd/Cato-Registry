from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from fastapi import status as http_status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import current_user
from app.db import SessionLocal, get_db
from app.models.asset import Asset
from app.models.enums import AssetType, Category, UserRole
from app.models.user import User
from app.repositories.assets import (
    AssetFilter,
    attach_counts,
    create_asset,
    delete_asset,
    get_asset_by_slug,
    list_assets,
    update_asset,
)
from app.schemas.asset import AssetCreate, AssetOut, AssetSummaryOut, AssetUpdate
from app.schemas.common import Page
from app.services.ai_summary import summarize_asset
from app.services.github_sync import sync_from_github

router = APIRouter(prefix="/assets", tags=["assets"])


async def _write_summary(slug: str, name: str, summary: str, readme: str) -> None:
    """Background task: generate and persist an AI summary for the published asset.

    Opens a fresh session via SessionLocal so the task is decoupled from the
    request lifecycle. A transient error or missing API key must not crash the
    worker — the caller must not rely on this completing synchronously.
    """
    try:
        text = await summarize_asset(name=name, summary=summary, readme=readme)
    except Exception:
        # A missing API key or transient Anthropic error must not crash the worker.
        return
    db = SessionLocal()
    try:
        asset = db.scalar(select(Asset).where(Asset.slug == slug))
        if asset is not None:
            asset.ai_summary = text
            db.commit()
    finally:
        db.close()


@router.get("", response_model=Page[AssetSummaryOut], response_model_by_alias=True)
def get_assets(
    db: Session = Depends(get_db),  # noqa: B008
    q: str | None = Query(default=None),
    category: Category | None = Query(default=None),  # noqa: B008
    type: list[AssetType] | None = Query(default=None),  # noqa: B008
    tag: list[str] | None = Query(default=None),  # noqa: B008
    author: str | None = Query(default=None),
    sort: str = Query(default="relevance"),
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page[AssetSummaryOut]:
    f = AssetFilter(
        query=q,
        category=category,
        types=type or [],
        tags=tag or [],
        author_handle=author,
        sort=sort,  # type: ignore[arg-type]
        limit=limit,
        offset=offset,
    )
    items, total = list_assets(db, f)
    return Page[AssetSummaryOut](
        items=[AssetSummaryOut.model_validate(a) for a in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=AssetOut,
    response_model_by_alias=True,
    status_code=http_status.HTTP_201_CREATED,
)
def publish(
    payload: AssetCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),  # noqa: B008
    user: User = Depends(current_user),  # noqa: B008
) -> AssetOut:
    try:
        a = create_asset(db, author=user, payload=payload)
    except ValueError as e:
        if str(e) == "slug_taken":
            raise HTTPException(409, "slug_taken") from e
        raise
    background.add_task(_write_summary, a.slug, a.name, a.summary, a.description_markdown)
    return AssetOut.model_validate(a)


@router.post("/{slug}/sync", response_model=AssetOut, response_model_by_alias=True)
async def sync(
    slug: str,
    db: Session = Depends(get_db),  # noqa: B008
    user: User = Depends(current_user),  # noqa: B008
) -> AssetOut:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    try:
        result = await sync_from_github(a)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    a.description_markdown = str(result["readme"])
    a.version = str(result["version"])
    a.size = f"~{result['size_kb']} KB"
    db.commit()
    db.refresh(a)
    attach_counts(db, [a])
    return AssetOut.model_validate(a)


@router.get("/{slug}", response_model=AssetOut, response_model_by_alias=True)
def get_asset(slug: str, db: Session = Depends(get_db)) -> AssetOut:  # noqa: B008
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(status_code=404, detail=f"Asset '{slug}' not found")
    return AssetOut.model_validate(a)


@router.put("/{slug}", response_model=AssetOut, response_model_by_alias=True)
def edit(
    slug: str,
    payload: AssetUpdate,
    db: Session = Depends(get_db),  # noqa: B008
    user: User = Depends(current_user),  # noqa: B008
) -> AssetOut:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    a = update_asset(db, a, payload)
    return AssetOut.model_validate(a)


@router.delete("/{slug}", status_code=http_status.HTTP_204_NO_CONTENT)
def remove(
    slug: str,
    db: Session = Depends(get_db),  # noqa: B008
    user: User = Depends(current_user),  # noqa: B008
) -> Response:
    a = get_asset_by_slug(db, slug)
    if a is None:
        raise HTTPException(404, "asset_not_found")
    if a.author_id != user.id and user.role is not UserRole.ADMIN:
        raise HTTPException(403, "forbidden")
    delete_asset(db, a)
    return Response(status_code=204)
