from fastapi import APIRouter

from app.api import (
    aggregation,
    ai_summarize,
    auth,
    dependencies,
    digest,
    export,
    integrations,
    milestones,
    notifications,
    risk_scan,
    risks,
    slack_events,
    status_entries,
    trends,
    users,
    workstreams,
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
# Routers with fixed-path prefixes must be registered before the generic
# workstreams router so their routes are not captured by the {workstream_id}
# path-parameter wildcard.
api_router.include_router(ai_summarize.router)
api_router.include_router(aggregation.router)
# dependencies and digest routers use /workstreams/dependencies* and /digest
# prefixes — must be registered before the /{workstream_id} wildcard.
api_router.include_router(dependencies.router)
api_router.include_router(digest.router)
api_router.include_router(export.router)
api_router.include_router(integrations.router)
api_router.include_router(notifications.router)
api_router.include_router(risk_scan.router)
api_router.include_router(slack_events.router)
# trends router must be registered before the workstreams router so that
# /workstreams/trends/summary and /workstreams/trends/snapshot are not
# captured by the /{workstream_id} path-parameter wildcard.
api_router.include_router(trends.router)
api_router.include_router(workstreams.router)
api_router.include_router(status_entries.router)
api_router.include_router(milestones.router)
api_router.include_router(risks.router)


@api_router.get("/status")
async def api_status() -> dict[str, str]:
    return {"status": "ok", "version": "0.1.0"}
