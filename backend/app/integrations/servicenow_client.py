"""ServiceNow integration client for the Waypoint Visibility Dashboard.

Fetches change requests and incidents from ServiceNow via the Table API.
When SERVICENOW_ENABLED=False all methods return stub data and log so the
dashboard continues to function without live credentials.

Per 12-INTEGRATIONS.md: ServiceNow is an optional data source. Sync writes
are the caller's responsibility; this client performs read-only operations.

Authentication: Basic auth with a dedicated service-account username/password.
In production these credentials are injected via AWS Secrets Manager
environment variables — they are never hardcoded or committed to source.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# ServiceNow Table API path.
_SNOW_TABLE_PATH = "/api/now/table"

# Fields to request for change requests.
_CHANGE_FIELDS = (
    "number,short_description,state,assignment_group,opened_at,expected_start,end_date"
)

# Fields to request for incidents.
_INCIDENT_FIELDS = (
    "number,short_description,severity,state,assignment_group,opened_at,resolved_at"
)


class ServiceNowClient:
    """Thin HTTP client for the ServiceNow Table API.

    Args:
        instance_url: ServiceNow instance URL, e.g.
            ``https://swa.service-now.com``.
        username:     Service-account username for Basic auth.
        password:     Service-account password for Basic auth.
    """

    def __init__(
        self,
        instance_url: str,
        username: str,
        password: str,
    ) -> None:
        self._instance_url = instance_url.rstrip("/")
        self._username = username
        self._password = password
        self._enabled = settings.SERVICENOW_ENABLED

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_change_requests(self, assignment_group: str) -> list[dict[str, Any]]:
        """Return open change requests assigned to *assignment_group*.

        Returns:
            List of dicts, each with keys:
                number (str): Change request number, e.g. ``CHG0001234``.
                short_description (str): One-line summary.
                state (str): Current state label.
                opened_at (str | None): ISO-8601 open timestamp.
                expected_start (str | None): Planned start date.
                end_date (str | None): Planned end date.
        """
        if not self._enabled:
            logger.info(
                "SERVICENOW_ENABLED=False; returning empty change requests "
                "for assignment_group=%r",
                assignment_group,
            )
            return []

        params = {
            "sysparm_query": (
                f"assignment_group.name={assignment_group}"
                "^stateNOT IN7,8"  # exclude Closed and Cancelled
            ),
            "sysparm_fields": _CHANGE_FIELDS,
            "sysparm_limit": 50,
        }

        try:
            records = self._table_get("change_request", params)
        except httpx.HTTPError as exc:
            logger.error(
                "ServiceNow API error fetching change requests for "
                "assignment_group=%r: %r",
                assignment_group,
                exc,
            )
            return []

        return [self._map_change_record(r) for r in records]

    def get_incidents(self, assignment_group: str) -> list[dict[str, Any]]:
        """Return active incidents assigned to *assignment_group*.

        Returns:
            List of dicts, each with keys:
                number (str): Incident number, e.g. ``INC0001234``.
                short_description (str): One-line summary.
                severity (str): Severity label.
                state (str): Current state label.
                opened_at (str | None): ISO-8601 open timestamp.
                resolved_at (str | None): ISO-8601 resolved timestamp; None when open.
        """
        if not self._enabled:
            logger.info(
                "SERVICENOW_ENABLED=False; returning empty incidents "
                "for assignment_group=%r",
                assignment_group,
            )
            return []

        params = {
            "sysparm_query": (
                f"assignment_group.name={assignment_group}"
                "^stateNOT IN6,7"  # exclude Resolved and Closed
            ),
            "sysparm_fields": _INCIDENT_FIELDS,
            "sysparm_limit": 50,
        }

        try:
            records = self._table_get("incident", params)
        except httpx.HTTPError as exc:
            logger.error(
                "ServiceNow API error fetching incidents for "
                "assignment_group=%r: %r",
                assignment_group,
                exc,
            )
            return []

        return [self._map_incident_record(r) for r in records]

    def sync_workstream_from_servicenow(
        self,
        workstream_id: str,
        assignment_group: str,
    ) -> dict[str, int]:
        """Pull ServiceNow data and return counts for the caller to persist.

        Fetches both change requests and incidents for *assignment_group*.
        Persistence is the caller's responsibility.

        Returns:
            Dict with keys:
                status_entries_created (int)
                milestones_updated (int)
        """
        if not self._enabled:
            logger.info(
                "SERVICENOW_ENABLED=False; returning stub sync result for "
                "workstream=%r assignment_group=%r",
                workstream_id,
                assignment_group,
            )
            return {"status_entries_created": 0, "milestones_updated": 0}

        changes = self.get_change_requests(assignment_group)
        incidents = self.get_incidents(assignment_group)

        logger.info(
            "ServiceNow sync complete: workstream=%r assignment_group=%r "
            "changes=%d incidents=%d",
            workstream_id,
            assignment_group,
            len(changes),
            len(incidents),
        )

        # Report a status entry for the snapshot plus zero milestones
        # (ServiceNow does not directly model milestones; callers map as needed).
        return {
            "status_entries_created": 1 if (changes or incidents) else 0,
            "milestones_updated": 0,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _http_client(self) -> httpx.Client:
        """Return an httpx.Client configured with Basic auth."""
        return httpx.Client(
            base_url=self._instance_url,
            auth=(self._username, self._password),
            headers={"Accept": "application/json"},
            timeout=15.0,
        )

    def _table_get(
        self,
        table: str,
        params: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """GET records from *table* using the ServiceNow Table API."""
        with self._http_client() as client:
            response = client.get(f"{_SNOW_TABLE_PATH}/{table}", params=params)
            response.raise_for_status()
            return response.json().get("result", [])

    @staticmethod
    def _map_change_record(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "number": record.get("number", ""),
            "short_description": record.get("short_description", ""),
            "state": record.get("state", ""),
            "opened_at": record.get("opened_at") or None,
            "expected_start": record.get("expected_start") or None,
            "end_date": record.get("end_date") or None,
        }

    @staticmethod
    def _map_incident_record(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "number": record.get("number", ""),
            "short_description": record.get("short_description", ""),
            "severity": record.get("severity", ""),
            "state": record.get("state", ""),
            "opened_at": record.get("opened_at") or None,
            "resolved_at": record.get("resolved_at") or None,
        }


# ---------------------------------------------------------------------------
# Module-level factory
# ---------------------------------------------------------------------------


def get_servicenow_client() -> ServiceNowClient:
    """Return a ServiceNowClient configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return ServiceNowClient(
        instance_url=settings.SERVICENOW_INSTANCE_URL,
        username=settings.SERVICENOW_USERNAME,
        password=settings.SERVICENOW_PASSWORD,
    )
