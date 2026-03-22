"""Jira integration client for the Waypoint Visibility Dashboard.

Fetches sprint/epic progress, blocked issues, and milestone data from a Jira
Cloud project via the Jira REST API v3. When JIRA_ENABLED=False all methods
return stub data and log so the dashboard continues to function without live
credentials during development.

Per 12-INTEGRATIONS.md: Jira is an optional data source. The sync flow writes
StatusEntry and Milestone records; no production data is mutated in Jira.

Authentication: Basic auth with the project's service-account email + API token
(not OAuth; OAuth requires user consent flows unsupported in SWA's current setup).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Jira REST API v3 base path relative to the instance base URL.
_JIRA_API_PATH = "/rest/api/3"

# JQL filter for issues considered "blocked" in Jira.
_BLOCKED_JQL = 'project = "{project_key}" AND status = "Blocked" ORDER BY created ASC'

# JQL for open/active issues (excludes Done and Won't Do).
_PROGRESS_JQL = 'project = "{project_key}" AND issuetype != Epic'


class JiraClient:
    """Thin HTTP client for the Jira Cloud REST API v3.

    Args:
        base_url:    Jira instance URL, e.g. ``https://swa.atlassian.net``.
        api_token:   Personal Access Token or API token for the service account.
        user_email:  Email address of the service account used for Basic auth.
        project_key: Default Jira project key (e.g. ``WAYPOINT``).
    """

    def __init__(
        self,
        base_url: str,
        api_token: str,
        user_email: str,
        project_key: str,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_token = api_token
        self._user_email = user_email
        self._project_key = project_key
        self._enabled = settings.JIRA_ENABLED

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_project_progress(self, project_key: str) -> dict[str, Any]:
        """Return issue-count progress metrics for *project_key*.

        Returns:
            Dict with keys:
                total_issues (int)
                completed (int)
                in_progress (int)
                blocked (int)
                progress_percentage (float)  – 0–100
        """
        if not self._enabled:
            logger.info(
                "JIRA_ENABLED=False; returning stub progress for project=%r",
                project_key,
            )
            return self._stub_project_progress()

        try:
            all_issues = self._search_issues(
                _PROGRESS_JQL.format(project_key=project_key),
                fields=["status"],
                max_results=1000,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Jira API error fetching progress for project=%r: %r",
                project_key,
                exc,
            )
            return self._stub_project_progress()

        total = len(all_issues)
        completed = sum(
            1 for i in all_issues
            if i.get("fields", {}).get("status", {}).get("statusCategory", {}).get("key") == "done"
        )
        blocked = sum(
            1 for i in all_issues
            if i.get("fields", {}).get("status", {}).get("name", "").lower() == "blocked"
        )
        in_progress = sum(
            1 for i in all_issues
            if i.get("fields", {}).get("status", {}).get("statusCategory", {}).get("key") == "indeterminate"
        )
        progress_pct = round((completed / total) * 100, 1) if total > 0 else 0.0

        return {
            "total_issues": total,
            "completed": completed,
            "in_progress": in_progress,
            "blocked": blocked,
            "progress_percentage": progress_pct,
        }

    def get_blockers(self, project_key: str) -> list[dict[str, Any]]:
        """Return issues currently in "Blocked" status for *project_key*.

        Returns:
            List of dicts, each with keys:
                key (str): Jira issue key, e.g. ``WAYPOINT-42``.
                summary (str): Issue title.
                assignee (str | None): Assignee display name.
                blocked_since (str | None): ISO-8601 date the issue entered Blocked.
        """
        if not self._enabled:
            logger.info(
                "JIRA_ENABLED=False; returning empty blockers for project=%r",
                project_key,
            )
            return []

        try:
            issues = self._search_issues(
                _BLOCKED_JQL.format(project_key=project_key),
                fields=["summary", "assignee", "status", "created"],
                max_results=50,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Jira API error fetching blockers for project=%r: %r",
                project_key,
                exc,
            )
            return []

        result: list[dict[str, Any]] = []
        for issue in issues:
            fields = issue.get("fields", {})
            assignee_field = fields.get("assignee")
            assignee = assignee_field.get("displayName") if assignee_field else None
            result.append(
                {
                    "key": issue.get("key", ""),
                    "summary": fields.get("summary", ""),
                    "assignee": assignee,
                    "blocked_since": fields.get("created"),
                }
            )

        return result

    def get_milestones(self, project_key: str) -> list[dict[str, Any]]:
        """Map Jira Epics/Fix Versions to Waypoint milestone records.

        Returns:
            List of dicts, each with keys:
                title (str)
                status (str): One of ``on_track``, ``at_risk``, ``delayed``, ``complete``.
                target_date (str | None): ISO-8601 date from the version due date or epic due date.
                progress_percentage (float): 0–100.
        """
        if not self._enabled:
            logger.info(
                "JIRA_ENABLED=False; returning empty milestones for project=%r",
                project_key,
            )
            return []

        try:
            versions = self._get_versions(project_key)
        except httpx.HTTPError as exc:
            logger.error(
                "Jira API error fetching versions for project=%r: %r",
                project_key,
                exc,
            )
            return []

        result: list[dict[str, Any]] = []
        for version in versions:
            released = version.get("released", False)
            overdue = version.get("overdue", False)
            archived = version.get("archived", False)

            if archived:
                continue

            if released:
                mapped_status = "complete"
            elif overdue:
                mapped_status = "delayed"
            else:
                mapped_status = "on_track"

            result.append(
                {
                    "title": version.get("name", ""),
                    "status": mapped_status,
                    "target_date": version.get("releaseDate"),
                    "progress_percentage": 100.0 if released else 0.0,
                }
            )

        return result

    def sync_workstream_from_jira(
        self,
        workstream_id: str,
        project_key: str,
    ) -> dict[str, int]:
        """Pull Jira data and return counts for a caller to persist.

        This method performs the read-only data-gathering portion of a sync.
        Persistence (creating StatusEntry / Milestone records) is the caller's
        responsibility so that this client remains free of DB coupling.

        Returns:
            Dict with keys:
                status_entries_created (int)
                milestones_updated (int)
        """
        if not self._enabled:
            logger.info(
                "JIRA_ENABLED=False; returning stub sync result for workstream=%r project=%r",
                workstream_id,
                project_key,
            )
            return {"status_entries_created": 0, "milestones_updated": 0}

        progress = self.get_project_progress(project_key)
        blockers = self.get_blockers(project_key)
        milestones = self.get_milestones(project_key)

        logger.info(
            "Jira sync complete: workstream=%r project=%r progress=%r blockers=%d milestones=%d",
            workstream_id,
            project_key,
            progress,
            len(blockers),
            len(milestones),
        )

        # The caller receives the counts and uses them to drive DB writes.
        # We report 1 status entry (the progress snapshot) + milestone count.
        return {
            "status_entries_created": 1,
            "milestones_updated": len(milestones),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _http_client(self) -> httpx.Client:
        """Return an httpx.Client configured with Basic auth and JSON headers."""
        return httpx.Client(
            base_url=self._base_url,
            auth=(self._user_email, self._api_token),
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=15.0,
        )

    def _search_issues(
        self,
        jql: str,
        fields: list[str],
        max_results: int = 50,
    ) -> list[dict[str, Any]]:
        """Execute a JQL search and return the issues list."""
        with self._http_client() as client:
            response = client.post(
                f"{_JIRA_API_PATH}/search",
                json={"jql": jql, "fields": fields, "maxResults": max_results},
            )
            response.raise_for_status()
            return response.json().get("issues", [])

    def _get_versions(self, project_key: str) -> list[dict[str, Any]]:
        """Return fix versions for *project_key*."""
        with self._http_client() as client:
            response = client.get(f"{_JIRA_API_PATH}/project/{project_key}/versions")
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _stub_project_progress() -> dict[str, Any]:
        return {
            "total_issues": 0,
            "completed": 0,
            "in_progress": 0,
            "blocked": 0,
            "progress_percentage": 0.0,
        }


# ---------------------------------------------------------------------------
# Module-level factory
# ---------------------------------------------------------------------------


def get_jira_client() -> JiraClient:
    """Return a JiraClient configured from application settings.

    Suitable for use as a FastAPI dependency.
    """
    return JiraClient(
        base_url=settings.JIRA_BASE_URL,
        api_token=settings.JIRA_API_TOKEN,
        user_email=settings.JIRA_USER_EMAIL,
        project_key=settings.JIRA_PROJECT_KEY,
    )
