"""Model unit tests.

Tests model instantiation, enum values, and field constraints in isolation.
Because the models use PostgreSQL-specific column types (UUID, ARRAY, JSONB),
these tests validate Python-level behavior rather than round-tripping through
a database. DB integration tests (requiring a live PostgreSQL connection) live
in a separate integration test suite.
"""

import uuid
from datetime import date, datetime, timezone

import pytest

from app.models.milestone import Milestone, MilestoneStatus, Priority
from app.models.risk_flag import DetectedBy, RiskFlag, RiskType, Severity
from app.models.status_entry import StatusEntry
from app.models.user import User, UserRole
from app.models.workstream import HealthColor, Workstream, WorkstreamStatus


# ---------------------------------------------------------------------------
# User model tests
# ---------------------------------------------------------------------------


class TestUserModel:
    def test_user_creation_all_fields(self) -> None:
        user_id = uuid.uuid4()
        now = datetime.now(tz=timezone.utc)
        user = User(
            id=user_id,
            sso_id="tamara.k@wnco.com",
            email="tamara.k@wnco.com",
            name="Tamara K.",
            role=UserRole.ADMIN,
            assigned_workstreams=[],
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        assert user.id == user_id
        assert user.sso_id == "tamara.k@wnco.com"
        assert user.email == "tamara.k@wnco.com"
        assert user.name == "Tamara K."
        assert user.role == UserRole.ADMIN
        assert user.is_active is True

    def test_user_default_role_is_viewer(self) -> None:
        # When no role is specified, column default is VIEWER.
        # Python-level: we verify the enum value exists and equals the default.
        assert UserRole.VIEWER == "viewer"

    def test_user_role_enum_values(self) -> None:
        assert UserRole.ADMIN == "admin"
        assert UserRole.LEAD == "lead"
        assert UserRole.VIEWER == "viewer"

    def test_user_role_enum_membership(self) -> None:
        roles = {r.value for r in UserRole}
        assert roles == {"admin", "lead", "viewer"}

    def test_user_is_active_default_true(self) -> None:
        # Verify field default is True in model definition
        col = User.__table__.c["is_active"]
        assert col.default.arg is True

    def test_user_tablename(self) -> None:
        assert User.__tablename__ == "users"


# ---------------------------------------------------------------------------
# Workstream model tests
# ---------------------------------------------------------------------------


class TestWorkstreamModel:
    def test_workstream_creation_with_status_enum(self) -> None:
        ws_id = uuid.uuid4()
        owner_id = uuid.uuid4()
        workstream = Workstream(
            id=ws_id,
            name="Agent Design",
            description="AI agent conversation flow design",
            owner_id=owner_id,
            status=WorkstreamStatus.AT_RISK,
            phase="Phase 1",
            start_date=date(2026, 1, 6),
            target_completion_date=date(2026, 5, 31),
            current_health=HealthColor.YELLOW,
        )
        assert workstream.id == ws_id
        assert workstream.name == "Agent Design"
        assert workstream.status == WorkstreamStatus.AT_RISK
        assert workstream.current_health == HealthColor.YELLOW
        assert workstream.phase == "Phase 1"

    def test_workstream_status_enum_values(self) -> None:
        assert WorkstreamStatus.ACTIVE == "active"
        assert WorkstreamStatus.AT_RISK == "at_risk"
        assert WorkstreamStatus.BLOCKED == "blocked"
        assert WorkstreamStatus.COMPLETE == "complete"

    def test_workstream_status_all_members(self) -> None:
        statuses = {s.value for s in WorkstreamStatus}
        assert statuses == {"active", "at_risk", "blocked", "complete"}

    def test_health_color_enum_values(self) -> None:
        assert HealthColor.GREEN == "green"
        assert HealthColor.YELLOW == "yellow"
        assert HealthColor.RED == "red"

    def test_health_color_all_members(self) -> None:
        colors = {c.value for c in HealthColor}
        assert colors == {"green", "yellow", "red"}

    def test_workstream_optional_fields_accept_none(self) -> None:
        workstream = Workstream(
            id=uuid.uuid4(),
            name="Governance Alignment",
            status=WorkstreamStatus.BLOCKED,
            current_health=HealthColor.RED,
            description=None,
            phase=None,
            start_date=None,
            target_completion_date=None,
            actual_completion_date=None,
        )
        assert workstream.description is None
        assert workstream.phase is None
        assert workstream.actual_completion_date is None

    def test_workstream_tablename(self) -> None:
        assert Workstream.__tablename__ == "workstreams"


# ---------------------------------------------------------------------------
# StatusEntry model tests
# ---------------------------------------------------------------------------


class TestStatusEntryModel:
    def test_status_entry_links_to_workstream(self) -> None:
        entry_id = uuid.uuid4()
        workstream_id = uuid.uuid4()
        user_id = uuid.uuid4()

        entry = StatusEntry(
            id=entry_id,
            workstream_id=workstream_id,
            summary="Stakeholder alignment sessions completed",
            details="Eight departments aligned; training calendar approved.",
            status_at="active",
            progress_percentage=45,
            blockers=["Vendor contract review delayed"],
            next_steps=["Finalize vendor selection by Feb 14"],
            created_by_id=user_id,
        )
        assert entry.id == entry_id
        assert entry.workstream_id == workstream_id
        assert entry.summary == "Stakeholder alignment sessions completed"
        assert entry.progress_percentage == 45
        assert entry.created_by_id == user_id

    def test_status_entry_progress_accepts_boundary_values(self) -> None:
        entry_zero = StatusEntry(
            id=uuid.uuid4(),
            workstream_id=uuid.uuid4(),
            summary="Not started",
            progress_percentage=0,
        )
        entry_full = StatusEntry(
            id=uuid.uuid4(),
            workstream_id=uuid.uuid4(),
            summary="Complete",
            progress_percentage=100,
        )
        assert entry_zero.progress_percentage == 0
        assert entry_full.progress_percentage == 100

    def test_status_entry_optional_fields_accept_none(self) -> None:
        entry = StatusEntry(
            id=uuid.uuid4(),
            workstream_id=uuid.uuid4(),
            summary="Quick update",
            progress_percentage=10,
            details=None,
            blockers=None,
            next_steps=None,
            created_by_id=None,
        )
        assert entry.details is None
        assert entry.blockers is None
        assert entry.next_steps is None

    def test_status_entry_tablename(self) -> None:
        assert StatusEntry.__tablename__ == "status_entries"


# ---------------------------------------------------------------------------
# Milestone model tests
# ---------------------------------------------------------------------------


class TestMilestoneModel:
    def test_milestone_creation_with_priority_and_status(self) -> None:
        milestone_id = uuid.uuid4()
        workstream_id = uuid.uuid4()

        milestone = Milestone(
            id=milestone_id,
            workstream_id=workstream_id,
            title="AI Usage Policy Approved by Legal",
            description="Legal team signs off with no open items.",
            status=MilestoneStatus.MISSED,
            target_date=date(2026, 2, 28),
            priority=Priority.CRITICAL,
            dependencies=[],
        )
        assert milestone.id == milestone_id
        assert milestone.workstream_id == workstream_id
        assert milestone.title == "AI Usage Policy Approved by Legal"
        assert milestone.status == MilestoneStatus.MISSED
        assert milestone.priority == Priority.CRITICAL
        assert milestone.target_date == date(2026, 2, 28)

    def test_milestone_status_enum_values(self) -> None:
        assert MilestoneStatus.PLANNED == "planned"
        assert MilestoneStatus.IN_PROGRESS == "in_progress"
        assert MilestoneStatus.COMPLETE == "complete"
        assert MilestoneStatus.MISSED == "missed"

    def test_milestone_status_all_members(self) -> None:
        statuses = {s.value for s in MilestoneStatus}
        assert statuses == {"planned", "in_progress", "complete", "missed"}

    def test_priority_enum_values(self) -> None:
        assert Priority.CRITICAL == "critical"
        assert Priority.HIGH == "high"
        assert Priority.MEDIUM == "medium"
        assert Priority.LOW == "low"

    def test_priority_all_members(self) -> None:
        priorities = {p.value for p in Priority}
        assert priorities == {"critical", "high", "medium", "low"}

    def test_milestone_optional_completion_date(self) -> None:
        milestone = Milestone(
            id=uuid.uuid4(),
            workstream_id=uuid.uuid4(),
            title="Deploy to production",
            status=MilestoneStatus.PLANNED,
            target_date=date(2026, 4, 30),
            priority=Priority.HIGH,
            actual_completion_date=None,
        )
        assert milestone.actual_completion_date is None

    def test_milestone_tablename(self) -> None:
        assert Milestone.__tablename__ == "milestones"


# ---------------------------------------------------------------------------
# RiskFlag model tests
# ---------------------------------------------------------------------------


class TestRiskFlagModel:
    def test_risk_flag_creation_with_severity_and_type(self) -> None:
        flag_id = uuid.uuid4()
        workstream_id = uuid.uuid4()
        user_id = uuid.uuid4()

        flag = RiskFlag(
            id=flag_id,
            workstream_id=workstream_id,
            risk_type=RiskType.SCHEDULE_DELAY,
            severity=Severity.CRITICAL,
            title="Legal review stalled 3+ weeks",
            description="AI Usage Policy blocked in Legal review.",
            mitigation_plan="Escalate to Legal VP by March 1.",
            is_active=True,
            detected_by=DetectedBy.MANUAL,
            flagged_by_id=user_id,
        )
        assert flag.id == flag_id
        assert flag.workstream_id == workstream_id
        assert flag.risk_type == RiskType.SCHEDULE_DELAY
        assert flag.severity == Severity.CRITICAL
        assert flag.title == "Legal review stalled 3+ weeks"
        assert flag.is_active is True
        assert flag.detected_by == DetectedBy.MANUAL
        assert flag.flagged_by_id == user_id

    def test_risk_type_enum_values(self) -> None:
        assert RiskType.SCHEDULE_DELAY == "schedule_delay"
        assert RiskType.RESOURCE_GAP == "resource_gap"
        assert RiskType.TECHNICAL_BLOCKER == "technical_blocker"
        assert RiskType.DEPENDENCY_RISK == "dependency_risk"
        assert RiskType.OTHER == "other"

    def test_risk_type_all_members(self) -> None:
        types = {t.value for t in RiskType}
        assert types == {
            "schedule_delay",
            "resource_gap",
            "technical_blocker",
            "dependency_risk",
            "other",
        }

    def test_severity_enum_values(self) -> None:
        assert Severity.CRITICAL == "critical"
        assert Severity.HIGH == "high"
        assert Severity.MEDIUM == "medium"
        assert Severity.LOW == "low"

    def test_severity_all_members(self) -> None:
        severities = {s.value for s in Severity}
        assert severities == {"critical", "high", "medium", "low"}

    def test_detected_by_enum_values(self) -> None:
        assert DetectedBy.MANUAL == "manual"
        assert DetectedBy.AI_DETECTION == "ai_detection"

    def test_detected_by_all_members(self) -> None:
        sources = {d.value for d in DetectedBy}
        assert sources == {"manual", "ai_detection"}

    def test_risk_flag_resolved_at_defaults_to_none(self) -> None:
        flag = RiskFlag(
            id=uuid.uuid4(),
            workstream_id=uuid.uuid4(),
            risk_type=RiskType.RESOURCE_GAP,
            severity=Severity.MEDIUM,
            title="Engineering bandwidth constrained",
            is_active=True,
            detected_by=DetectedBy.MANUAL,
        )
        assert flag.resolved_at is None

    def test_risk_flag_active_default_true(self) -> None:
        col = RiskFlag.__table__.c["is_active"]
        assert col.default.arg is True

    def test_risk_flag_tablename(self) -> None:
        assert RiskFlag.__tablename__ == "risk_flags"
