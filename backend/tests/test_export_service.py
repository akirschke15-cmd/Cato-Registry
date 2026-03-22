"""Tests for ExportService.

All tests mock the database and service dependencies so this suite runs
without a live PostgreSQL instance. The focus is on the data contract:
correct structure, required fields, and slide count.
"""

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.services.export_service import (
    SLIDE_TYPE_BULLETS,
    SLIDE_TYPE_GRID,
    SLIDE_TYPE_MATRIX,
    SLIDE_TYPE_TIMELINE,
    SLIDE_TYPE_TITLE,
    ExportService,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

_WORKSTREAM_HEALTH_ROW: dict[str, Any] = {
    "workstream_id": "ws-001",
    "workstream_name": "Change Management",
    "workstream_status": "active",
    "latest_summary": "On track.",
    "progress_pct": 75.0,
    "active_blocker_count": 0,
    "active_risk_count": 1,
    "has_critical_risk": False,
    "days_remaining_pct": 40.0,
    "health_score": 0.8,
    "health_color": "green",
}

_RISK_ROW: dict[str, Any] = {
    "id": "risk-001",
    "title": "Legal review blocked",
    "workstream_name": "Governance Alignment",
    "severity": "high",
    "risk_type": "dependency_risk",
    "mitigation_plan": "Escalate to VP channel.",
}

_MILESTONE_ROW: dict[str, Any] = {
    "id": "ms-001",
    "title": "Phase 1 Launch",
    "workstream_name": "Platform",
    "status": "in_progress",
    "target_date": "2026-04-15",
    "priority": "high",
}


def _make_export_data(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "generated_at": "2026-03-22T07:00:00Z",
        "report_date": "2026-03-22",
        "summary_stats": {
            "total_workstreams": 1,
            "green_count": 1,
            "yellow_count": 0,
            "red_count": 0,
            "avg_progress_pct": 75.0,
            "active_risk_count": 1,
        },
        "workstreams": [_WORKSTREAM_HEALTH_ROW],
        "risk_matrix": [_RISK_ROW],
        "milestones": [_MILESTONE_ROW],
        "health_trends": [],
        "recommendations": ["Maintain current cadence."],
    }
    base.update(overrides)
    return base


@pytest.fixture
def service() -> ExportService:
    return ExportService()


@pytest.fixture
def mock_db() -> MagicMock:
    return MagicMock()


# ---------------------------------------------------------------------------
# generate_export_data
# ---------------------------------------------------------------------------


class TestGenerateExportData:
    """Tests for ExportService.generate_export_data."""

    def test_returns_all_required_sections(self, service: ExportService, mock_db: MagicMock) -> None:
        """generate_export_data must return every section the renderers rely on."""
        with (
            patch.object(service, "_fetch_workstreams", return_value=[]),
            patch.object(service, "_compute_health_rows", return_value=[]),
            patch.object(service, "_fetch_active_risks", return_value=[]),
            patch.object(service, "_fetch_upcoming_milestones", return_value=[]),
            patch.object(service, "_fetch_recent_trends", return_value=[]),
        ):
            result = service.generate_export_data(mock_db)

        required_keys = {
            "generated_at",
            "report_date",
            "summary_stats",
            "workstreams",
            "risk_matrix",
            "milestones",
            "health_trends",
            "recommendations",
        }
        assert required_keys.issubset(result.keys()), (
            f"Missing keys: {required_keys - result.keys()}"
        )

    def test_summary_stats_contains_required_fields(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        health_rows = [_WORKSTREAM_HEALTH_ROW]
        with (
            patch.object(service, "_fetch_workstreams", return_value=[MagicMock()]),
            patch.object(service, "_compute_health_rows", return_value=health_rows),
            patch.object(service, "_fetch_active_risks", return_value=[]),
            patch.object(service, "_fetch_upcoming_milestones", return_value=[]),
            patch.object(service, "_fetch_recent_trends", return_value=[]),
        ):
            result = service.generate_export_data(mock_db)

        stats = result["summary_stats"]
        required_stat_keys = {
            "total_workstreams",
            "green_count",
            "yellow_count",
            "red_count",
            "avg_progress_pct",
            "active_risk_count",
        }
        assert required_stat_keys.issubset(stats.keys())

    def test_workstreams_list_passes_through(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        health_rows = [_WORKSTREAM_HEALTH_ROW]
        with (
            patch.object(service, "_fetch_workstreams", return_value=[MagicMock()]),
            patch.object(service, "_compute_health_rows", return_value=health_rows),
            patch.object(service, "_fetch_active_risks", return_value=[]),
            patch.object(service, "_fetch_upcoming_milestones", return_value=[]),
            patch.object(service, "_fetch_recent_trends", return_value=[]),
        ):
            result = service.generate_export_data(mock_db)

        assert result["workstreams"] == health_rows

    def test_recommendations_is_non_empty_list(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        with (
            patch.object(service, "_fetch_workstreams", return_value=[]),
            patch.object(service, "_compute_health_rows", return_value=[]),
            patch.object(service, "_fetch_active_risks", return_value=[]),
            patch.object(service, "_fetch_upcoming_milestones", return_value=[]),
            patch.object(service, "_fetch_recent_trends", return_value=[]),
        ):
            result = service.generate_export_data(mock_db)

        # With no data, the fallback recommendation should still be populated.
        assert isinstance(result["recommendations"], list)
        assert len(result["recommendations"]) >= 1

    def test_red_workstream_generates_escalation_recommendation(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        red_row = {**_WORKSTREAM_HEALTH_ROW, "health_color": "red", "workstream_name": "Governance Alignment"}
        with (
            patch.object(service, "_fetch_workstreams", return_value=[MagicMock()]),
            patch.object(service, "_compute_health_rows", return_value=[red_row]),
            patch.object(service, "_fetch_active_risks", return_value=[]),
            patch.object(service, "_fetch_upcoming_milestones", return_value=[]),
            patch.object(service, "_fetch_recent_trends", return_value=[]),
        ):
            result = service.generate_export_data(mock_db)

        assert any(
            "Governance Alignment" in rec for rec in result["recommendations"]
        ), "Expected an escalation recommendation for the red workstream."


# ---------------------------------------------------------------------------
# generate_ppt_data
# ---------------------------------------------------------------------------


class TestGeneratePptData:
    """Tests for ExportService.generate_ppt_data."""

    def test_returns_correct_slide_count(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        assert result["slide_count"] == 6
        assert len(result["slides"]) == 6

    def test_each_slide_has_required_fields(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        required_slide_keys = {"slide_number", "title", "subtitle", "content_type", "content", "notes"}

        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        for i, slide in enumerate(result["slides"]):
            missing = required_slide_keys - slide.keys()
            assert not missing, f"Slide {i + 1} is missing keys: {missing}"

    def test_slide_1_is_title_type(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_1 = result["slides"][0]
        assert slide_1["slide_number"] == 1
        assert slide_1["content_type"] == SLIDE_TYPE_TITLE

    def test_slide_2_executive_summary_is_bullets(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_2 = result["slides"][1]
        assert slide_2["slide_number"] == 2
        assert slide_2["content_type"] == SLIDE_TYPE_BULLETS
        assert "items" in slide_2["content"]

    def test_slide_3_health_dashboard_is_grid(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_3 = result["slides"][2]
        assert slide_3["slide_number"] == 3
        assert slide_3["content_type"] == SLIDE_TYPE_GRID
        assert "columns" in slide_3["content"]
        assert "rows" in slide_3["content"]

    def test_slide_4_risk_matrix_type(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_4 = result["slides"][3]
        assert slide_4["slide_number"] == 4
        assert slide_4["content_type"] == SLIDE_TYPE_MATRIX

    def test_slide_5_milestones_is_timeline(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_5 = result["slides"][4]
        assert slide_5["slide_number"] == 5
        assert slide_5["content_type"] == SLIDE_TYPE_TIMELINE

    def test_slide_6_recommendations_is_bullets(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        slide_6 = result["slides"][5]
        assert slide_6["slide_number"] == 6
        assert slide_6["content_type"] == SLIDE_TYPE_BULLETS

    def test_slides_numbered_sequentially(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        for idx, slide in enumerate(result["slides"]):
            assert slide["slide_number"] == idx + 1

    def test_title_slide_content_has_headline_and_date(
        self, service: ExportService, mock_db: MagicMock
    ) -> None:
        export_data = _make_export_data()
        with patch.object(service, "generate_export_data", return_value=export_data):
            result = service.generate_ppt_data(mock_db)

        content = result["slides"][0]["content"]
        assert "headline" in content
        assert "date" in content
        assert content["date"] == "2026-03-22"


# ---------------------------------------------------------------------------
# generate_pdf_report
# ---------------------------------------------------------------------------


class TestGeneratePdfReport:
    """Tests for ExportService.generate_pdf_report."""

    def test_returns_bytes(self, service: ExportService) -> None:
        export_data = _make_export_data()
        result = service.generate_pdf_report(export_data)
        assert isinstance(result, bytes)

    def test_html_contains_report_date(self, service: ExportService) -> None:
        export_data = _make_export_data()
        html = service.generate_pdf_report(export_data).decode("utf-8")
        assert "2026-03-22" in html

    def test_html_contains_workstream_name(self, service: ExportService) -> None:
        export_data = _make_export_data()
        html = service.generate_pdf_report(export_data).decode("utf-8")
        assert "Change Management" in html

    def test_html_contains_all_six_page_sections(self, service: ExportService) -> None:
        export_data = _make_export_data()
        html = service.generate_pdf_report(export_data).decode("utf-8")
        # Each logical page is wrapped in a <section> tag.
        assert html.count("<section") == 6
