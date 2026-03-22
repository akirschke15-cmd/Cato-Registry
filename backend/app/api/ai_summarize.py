"""AI summarization endpoints for the Waypoint Visibility Dashboard.

Endpoints:
    POST /workstreams/summarize                  – executive summary across workstreams
    GET  /workstreams/{id}/executive-summary     – cached or on-demand single-workstream summary
    POST /workstreams/{id}/predict-milestones    – milestone health prediction for one workstream

All endpoints require authentication. Generating summaries is available to all
authenticated users; the underlying AI call is gated by the ENABLE_AI_SUMMARIZATION
feature flag.
"""

import logging
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.models.milestone import Milestone
from app.models.status_entry import StatusEntry
from app.services.ai_service import AIService, get_ai_service
from app.services import workstream_service

logger = logging.getLogger(__name__)

# No router prefix; path segments are explicit per route so that this router
# can be registered before the generic /workstreams/{id} router in router.py.
router = APIRouter(tags=["ai-summarization"])


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------


class SummarizeRequest(BaseModel):
    """Request body for POST /workstreams/summarize."""

    workstream_ids: list[str] = Field(
        default_factory=list,
        description="UUIDs of workstreams to include. Empty list means all active workstreams.",
    )
    include_risks: bool = Field(
        default=True,
        description="Whether to include key_risks in the summary output.",
    )
    tone: Literal["executive", "technical"] = Field(
        default="executive",
        description="Narrative tone for the generated summary.",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _workstream_to_summary_dict(ws: object) -> dict:
    """Convert a Workstream ORM model to the dict shape expected by the AI prompt."""
    return {
        "name": getattr(ws, "name", ""),
        "owner": str(getattr(ws, "created_by", "")),
        "status": getattr(ws, "status", ""),
        "progress_percentage": getattr(ws, "progress_percentage", 0),
        "health": getattr(ws, "current_health", ""),
        "target_date": (
            getattr(ws, "target_completion_date").isoformat()
            if getattr(ws, "target_completion_date", None)
            else None
        ),
        "days_remaining": None,  # Populated by aggregation layer if available.
        "latest_update": None,
        "active_risks": [],
        "upcoming_milestones": [],
    }


# ---------------------------------------------------------------------------
# POST /workstreams/summarize
# ---------------------------------------------------------------------------


@router.post("/workstreams/summarize", response_model=dict, status_code=status.HTTP_200_OK)
async def summarize_workstreams(
    body: SummarizeRequest,
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
    ai_service: AIService = Depends(get_ai_service),
) -> dict:
    """Generate an AI executive summary across the requested workstreams.

    When workstream_ids is empty the summary covers all active workstreams.
    The response always includes the summary text; key_risks and recommendations
    are omitted from the envelope when include_risks is False.
    """
    # Fetch workstreams from the database.
    if body.workstream_ids:
        try:
            uuids = [UUID(wid) for wid in body.workstream_ids]
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "INVALID_UUID", "message": str(exc)},
            )
        workstreams = [workstream_service.get_workstream(db, uid) for uid in uuids]
    else:
        # Fetch all non-complete workstreams.
        items, _ = workstream_service.list_workstreams(db=db, page=1, limit=100)
        workstreams = items

    if not workstreams:
        return {
            "data": {
                "summary": "No workstreams found matching the request.",
                "key_risks": [],
                "recommendations": [],
                "confidence_score": 0.0,
            }
        }

    workstreams_data = [_workstream_to_summary_dict(ws) for ws in workstreams]

    logger.info(
        "Generating executive summary workstream_count=%d tone=%s user=%s",
        len(workstreams_data),
        body.tone,
        _current_user.get("sub"),
    )

    result = ai_service.generate_executive_summary(workstreams_data)

    # Honour include_risks=False by stripping risk/recommendation fields.
    if not body.include_risks:
        result = {
            "summary": result["summary"],
            "confidence_score": result["confidence_score"],
        }

    return {"data": result}


# ---------------------------------------------------------------------------
# GET /workstreams/{id}/executive-summary
# ---------------------------------------------------------------------------


@router.get("/workstreams/{workstream_id}/executive-summary", response_model=dict)
async def get_executive_summary(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
    ai_service: AIService = Depends(get_ai_service),
) -> dict:
    """Return a generated executive summary for a single workstream.

    In a production deployment this would check Redis for a cached result
    (TTL 1 hour per 05-AI-PIPELINE.md) and only call Claude on a cache miss.
    The cache layer is omitted here because Redis is not a hard requirement
    for the Phase 1 delivery scope.

    Raises 404 when the workstream does not exist.
    """
    workstream = workstream_service.get_workstream(db, workstream_id)
    workstream_data = _workstream_to_summary_dict(workstream)

    logger.info(
        "Generating single-workstream executive summary id=%s user=%s",
        workstream_id,
        _current_user.get("sub"),
    )

    result = ai_service.generate_executive_summary([workstream_data])
    return {"data": result}


# ---------------------------------------------------------------------------
# POST /workstreams/{id}/predict-milestones
# ---------------------------------------------------------------------------


@router.post("/workstreams/{workstream_id}/predict-milestones", response_model=dict)
async def predict_milestones(
    workstream_id: UUID,
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
    ai_service: AIService = Depends(get_ai_service),
) -> dict:
    """Run milestone health prediction for a single workstream.

    Returns miss_probability, reasoning, and confidence for each milestone
    associated with the workstream.

    Raises 404 when the workstream does not exist.
    """
    # Verify workstream exists (raises 404 if not).
    workstream_service.get_workstream(db, workstream_id)

    # Fetch milestones and recent status entries directly via SQLAlchemy.
    milestone_rows = db.scalars(
        select(Milestone)
        .where(Milestone.workstream_id == workstream_id)
        .order_by(Milestone.target_date)
    ).all()

    status_rows = db.scalars(
        select(StatusEntry)
        .where(StatusEntry.workstream_id == workstream_id)
        .order_by(StatusEntry.created_at.desc())
        .limit(7)
    ).all()

    # Convert ORM objects to plain dicts.
    milestone_dicts = [
        {
            "id": str(ms.id),
            "title": ms.title,
            "target_date": ms.target_date.isoformat() if ms.target_date else None,
            "status": ms.status,
            "description": getattr(ms, "description", None),
        }
        for ms in milestone_rows
    ]

    entry_dicts = [
        {
            "entry_date": se.created_at.isoformat() if se.created_at else None,
            "summary": getattr(se, "summary", ""),
            "blockers": getattr(se, "blockers", []) or [],
        }
        for se in status_rows
    ]

    logger.info(
        "Running milestone prediction workstream=%s milestones=%d user=%s",
        workstream_id,
        len(milestone_dicts),
        _current_user.get("sub"),
    )

    predictions = ai_service.predict_milestone_health(milestone_dicts, entry_dicts)
    return {
        "data": predictions,
        "meta": {"milestones_evaluated": len(milestone_dicts)},
    }
