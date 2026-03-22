"""Export endpoints for meeting-ready report generation.

Endpoints:
    GET  /export/data         – full export data as JSON
    GET  /export/ppt-data     – PPT slide structure as JSON
    POST /export/generate-pdf – returns UTF-8 HTML bytes suitable for PDF printing
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.services.export_service import ExportService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/export", tags=["export"])

_export_service = ExportService()


@router.get("/data", response_model=dict)
async def get_export_data(
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> dict:
    """Return the full export payload as JSON.

    Assembles all workstream health scores, risks, milestones, trend data,
    and recommendations into a single structured response.  This endpoint
    feeds any custom rendering pipeline the caller wants to use.
    """
    data = _export_service.generate_export_data(db)
    return {"data": data}


@router.get("/ppt-data", response_model=dict)
async def get_ppt_data(
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> dict:
    """Return structured slide data for PowerPoint generation.

    The response contains a `slides` array where each element describes one
    slide: title, subtitle, content_type, content, and presenter notes.
    The structure is designed to be consumed directly by the SWA PPT template
    skill without further transformation.
    """
    ppt_data = _export_service.generate_ppt_data(db)
    return {"data": ppt_data}


@router.post("/generate-pdf")
async def generate_pdf(
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
) -> Response:
    """Generate and return a printable HTML report as bytes.

    The response Content-Type is text/html.  Clients can open this in a
    browser and use the browser's print dialog (or Ctrl+P) to save as PDF,
    or pipe it through a headless renderer such as Puppeteer or WeasyPrint.

    The HTML includes page-break directives so each report section prints on
    its own page.
    """
    export_data = _export_service.generate_export_data(db)
    pdf_bytes = _export_service.generate_pdf_report(export_data)

    logger.info(
        "PDF report generated size=%d bytes user=%s",
        len(pdf_bytes),
        _current_user.get("sub") if _current_user else "anonymous",
    )

    return Response(
        content=pdf_bytes,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": "inline; filename=waypoint-status-report.html"
        },
    )
