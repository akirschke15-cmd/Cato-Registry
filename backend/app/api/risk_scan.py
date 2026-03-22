"""Risk scanning endpoints for the Waypoint Visibility Dashboard.

Endpoints:
    POST /workstreams/{workstream_id}/scan-risks   – scan one workstream (lead or admin)
    POST /workstreams/scan-all-risks               – scan all workstreams (admin only)

Both endpoints run the rule-based detectors, persist newly detected risks, and
return the list of flags created in this run.
"""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_db, require_admin, require_lead_or_admin
from app.schemas.risk_flag import RiskFlagResponse
from app.services import risk_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["risk-scan"])


@router.post(
    "/workstreams/{workstream_id}/scan-risks",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def scan_workstream(
    workstream_id: UUID,
    current_user: Annotated[dict, Depends(require_lead_or_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Run risk detection on a single workstream and persist new flags.

    Restricted to leads and admins. Returns only risks created in this scan
    (pre-existing active risks are skipped).
    """
    detected = risk_service.scan_workstream_risks(db, workstream_id)
    created_flags = risk_service.auto_create_risks(db, workstream_id, detected)

    logger.info(
        "Risk scan triggered by user=%s workstream=%s new_flags=%d",
        current_user.get("sub"),
        workstream_id,
        len(created_flags),
    )

    return {
        "data": [
            RiskFlagResponse.model_validate(flag).model_dump(mode="json")
            for flag in created_flags
        ],
        "meta": {
            "detected": len(detected),
            "created": len(created_flags),
        },
    }


@router.post(
    "/workstreams/scan-all-risks",
    status_code=status.HTTP_200_OK,
    response_model=dict,
)
async def scan_all_workstreams(
    current_user: Annotated[dict, Depends(require_admin)],
    db: Session = Depends(get_db),
) -> dict:
    """Run risk detection across all active workstreams and persist new flags.

    Admin-only. Returns a summary keyed by workstream_id with the count of
    risks detected and flags created.
    """
    results_by_ws = risk_service.scan_all_workstreams(db)

    summary: dict[str, dict] = {}
    total_created = 0

    for ws_id_str, detected in results_by_ws.items():
        created_flags = risk_service.auto_create_risks(
            db, UUID(ws_id_str), detected
        )
        summary[ws_id_str] = {
            "detected": len(detected),
            "created": len(created_flags),
            "new_flags": [
                RiskFlagResponse.model_validate(f).model_dump(mode="json")
                for f in created_flags
            ],
        }
        total_created += len(created_flags)

    logger.info(
        "Bulk risk scan triggered by user=%s workstreams=%d total_new_flags=%d",
        current_user.get("sub"),
        len(results_by_ws),
        total_created,
    )

    return {
        "data": summary,
        "meta": {
            "workstreams_scanned": len(results_by_ws),
            "total_created": total_created,
        },
    }
