"""Cross-workstream dependency and cascade risk endpoints.

Endpoints:
    GET  /workstreams/dependencies          – Return the full dependency graph
    GET  /workstreams/dependencies/alerts   – Return current cascade risk alerts
    POST /workstreams/dependencies/analyze  – Run analysis and return results

All three endpoints require authentication. The analyze endpoint runs analysis
against live workstream health data from the database.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.models.workstream import Workstream, WorkstreamStatus
from app.services.dependency_analyzer import DependencyAnalyzer, get_dependency_analyzer
from app.services.status_aggregator import aggregate_workstream_status

logger = logging.getLogger(__name__)

# No prefix here; path prefix /workstreams is embedded in route paths to
# allow this router to coexist with the workstreams router without a
# duplicate prefix registration.
router = APIRouter(tags=["dependencies"])


@router.get(
    "/workstreams/dependencies",
    status_code=200,
    response_model=dict,
)
async def get_dependency_graph(
    _current_user: Annotated[dict, Depends(get_current_user)],
    analyzer: DependencyAnalyzer = Depends(get_dependency_analyzer),
) -> dict:
    """Return the full Waypoint workstream dependency graph.

    The graph includes node names, directed edges with dependency type and
    description, and an adjacency list suitable for frontend visualization.
    No database access is required — the dependency topology is static.
    """
    graph = analyzer.get_dependency_graph()
    return {"data": graph}


@router.get(
    "/workstreams/dependencies/alerts",
    status_code=200,
    response_model=dict,
)
async def get_dependency_alerts(
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
    analyzer: DependencyAnalyzer = Depends(get_dependency_analyzer),
) -> dict:
    """Return current cascade risk alerts based on live workstream health.

    Fetches health data for all active workstreams, evaluates each dependency
    edge, and returns alerts for any upstream workstream that is degraded.
    """
    workstream_health = _fetch_workstream_health_list(db)
    dependencies = analyzer.define_dependencies()
    alerts = analyzer.analyze_cascade_risks(workstream_health, dependencies)

    logger.info(
        "Dependency alert scan complete: %d workstreams evaluated, %d alerts generated.",
        len(workstream_health),
        len(alerts),
    )

    return {
        "data": {
            "alerts": alerts,
            "alert_count": len(alerts),
            "workstream_count": len(workstream_health),
        }
    }


@router.post(
    "/workstreams/dependencies/analyze",
    status_code=200,
    response_model=dict,
)
async def analyze_dependencies(
    _current_user: Annotated[dict, Depends(get_current_user)],
    db: Session = Depends(get_db),
    analyzer: DependencyAnalyzer = Depends(get_dependency_analyzer),
) -> dict:
    """Run a full dependency analysis and return results with graph context.

    Combines the dependency graph with current cascade alerts into a single
    response for clients that need both structures (e.g., a risk dashboard
    that visualizes the graph and highlights degraded edges simultaneously).
    """
    workstream_health = _fetch_workstream_health_list(db)
    dependencies = analyzer.define_dependencies()
    alerts = analyzer.analyze_cascade_risks(workstream_health, dependencies)
    graph = analyzer.get_dependency_graph()

    logger.info(
        "Dependency analysis complete: %d workstreams, %d alerts, %d edges.",
        len(workstream_health),
        len(alerts),
        len(graph.get("edges", [])),
    )

    return {
        "data": {
            "graph": graph,
            "alerts": alerts,
            "alert_count": len(alerts),
            "workstream_health": workstream_health,
        }
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _fetch_workstream_health_list(db: Session) -> list[dict]:
    """Fetch and aggregate health data for all non-complete workstreams.

    Returns a list of dicts with: name, health, status, health_score.
    Workstreams that fail aggregation are skipped with a warning.
    """
    stmt = select(Workstream).where(Workstream.status != WorkstreamStatus.COMPLETE)
    active_workstreams = list(db.scalars(stmt).all())

    results: list[dict] = []
    for ws in active_workstreams:
        try:
            breakdown = aggregate_workstream_status(db, ws.id)
            results.append(
                {
                    "name": ws.name,
                    "health": breakdown["health_color"],
                    "status": breakdown["workstream_status"],
                    "health_score": breakdown["health_score"],
                    "active_risk_count": breakdown["active_risk_count"],
                    "has_critical_risk": breakdown["has_critical_risk"],
                }
            )
        except Exception:
            logger.exception(
                "Failed to aggregate health for workstream=%s; skipping from dependency analysis.",
                ws.id,
            )

    return results
