"""Dev seed data for the Waypoint Visibility Dashboard.

Creates realistic Waypoint program data including users, workstreams, status
entries, milestones, and risk flags. Idempotent: checks for existing records
before inserting.

Run via:
    cd backend && python -m app.db.seed
"""

import logging
import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.base import Base
from app.models.milestone import Milestone, MilestoneStatus, Priority
from app.models.risk_flag import DetectedBy, RiskFlag, RiskType, Severity
from app.models.status_entry import StatusEntry
from app.models.user import User, UserRole
from app.models.workstream import HealthColor, Workstream, WorkstreamStatus

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Seed payload definitions
# ---------------------------------------------------------------------------

SEED_USERS = [
    {
        "sso_id": "tamara.k@wnco.com",
        "email": "tamara.k@wnco.com",
        "name": "Tamara K.",
        "role": UserRole.ADMIN,
        "is_active": True,
    },
    {
        "sso_id": "alex.m@wnco.com",
        "email": "alex.m@wnco.com",
        "name": "Alex M.",
        "role": UserRole.LEAD,
        "is_active": True,
    },
    {
        "sso_id": "isaac.r@wnco.com",
        "email": "isaac.r@wnco.com",
        "name": "Isaac R.",
        "role": UserRole.VIEWER,
        "is_active": True,
    },
]

# Workstream definitions -- owner resolved by sso_id at seed time
SEED_WORKSTREAMS = [
    {
        "name": "Change Management",
        "description": (
            "Organizational change management strategy for the Waypoint AI "
            "program, covering communication plans, training rollouts, and "
            "stakeholder engagement across all Southwest departments."
        ),
        "owner_sso_id": "alex.m@wnco.com",
        "status": WorkstreamStatus.ACTIVE,
        "phase": "Phase 1",
        "start_date": date(2026, 1, 6),
        "target_completion_date": date(2026, 6, 30),
        "current_health": HealthColor.GREEN,
    },
    {
        "name": "Agent Design",
        "description": (
            "Design and specification of AI agents for customer-facing and "
            "internal workflows, including conversation flows, escalation logic, "
            "and persona guidelines for the Waypoint agent fleet."
        ),
        "owner_sso_id": "alex.m@wnco.com",
        "status": WorkstreamStatus.AT_RISK,
        "phase": "Phase 1",
        "start_date": date(2026, 1, 6),
        "target_completion_date": date(2026, 5, 31),
        "current_health": HealthColor.YELLOW,
    },
    {
        "name": "Governance Alignment",
        "description": (
            "Aligning AI usage policies, data handling standards, and risk "
            "frameworks with SWA Legal, Compliance, and Technology Risk. "
            "Includes model approval workflows and audit trail requirements."
        ),
        "owner_sso_id": "tamara.k@wnco.com",
        "status": WorkstreamStatus.BLOCKED,
        "phase": "Phase 0",
        "start_date": date(2025, 11, 1),
        "target_completion_date": date(2026, 3, 31),
        "current_health": HealthColor.RED,
    },
    {
        "name": "AgentOps",
        "description": (
            "Operational infrastructure for running, monitoring, and iterating "
            "on production AI agents. Covers deployment pipelines, observability "
            "dashboards, incident response, and SLA tracking for agent uptime."
        ),
        "owner_sso_id": "isaac.r@wnco.com",
        "status": WorkstreamStatus.ACTIVE,
        "phase": "Phase 1",
        "start_date": date(2026, 2, 3),
        "target_completion_date": date(2026, 7, 31),
        "current_health": HealthColor.GREEN,
    },
    {
        "name": "Platform",
        "description": (
            "Core infrastructure layer supporting all Waypoint workstreams: "
            "API gateway, model routing, authentication integration with SWA SSO, "
            "data pipelines, and shared tooling for agent development teams."
        ),
        "owner_sso_id": "alex.m@wnco.com",
        "status": WorkstreamStatus.ACTIVE,
        "phase": "Phase 1",
        "start_date": date(2026, 1, 6),
        "target_completion_date": date(2026, 8, 31),
        "current_health": HealthColor.GREEN,
    },
]

# Status entries keyed by workstream name. created_by_sso_id resolved at seed time.
SEED_STATUS_ENTRIES = {
    "Change Management": [
        {
            "summary": "Stakeholder alignment sessions completed for Ops and Customer Service",
            "details": (
                "Held kick-off sessions with Ops leadership (8 attendees) and "
                "Customer Service directors (12 attendees). Training calendar drafted "
                "for Q1. Communication plan v1 approved by Tamara."
            ),
            "status_at": "active",
            "progress_percentage": 35,
            "blockers": [],
            "next_steps": [
                "Schedule alignment sessions for Technology and Finance departments",
                "Finalize training vendor selection by Feb 14",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "summary": "Training content framework drafted; vendor evaluation in progress",
            "details": (
                "Three training vendors shortlisted. Content framework covers "
                "role-based tracks: leaders, individual contributors, and power users. "
                "Pilot cohort identified: 25 people from Customer Relations."
            ),
            "status_at": "active",
            "progress_percentage": 45,
            "blockers": ["Vendor contract review delayed pending Legal bandwidth"],
            "next_steps": [
                "Complete vendor scoring rubric by Feb 21",
                "Present vendor recommendation to Tamara",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "summary": "Pilot training cohort defined; communication templates ready",
            "details": (
                "25-person pilot cohort confirmed. Email communication templates "
                "reviewed and approved. Town hall scheduled for March 5 with "
                "all-hands Waypoint update agenda."
            ),
            "status_at": "active",
            "progress_percentage": 55,
            "blockers": [],
            "next_steps": [
                "Launch pilot training week of March 10",
                "Collect NPS feedback from pilot cohort",
            ],
            "created_by_sso_id": "tamara.k@wnco.com",
        },
    ],
    "Agent Design": [
        {
            "summary": "Customer inquiry agent conversation flows drafted for 8 use cases",
            "details": (
                "Eight high-volume customer inquiry types documented with full "
                "conversation flow maps: flight status, baggage, rapid rewards, "
                "change/cancel, upgrades, international, accessibility, and general. "
                "Escalation logic reviewed with Customer Service SMEs."
            ),
            "status_at": "active",
            "progress_percentage": 40,
            "blockers": [
                "Persona guidelines pending Brand team sign-off (3 weeks delayed)"
            ],
            "next_steps": [
                "Complete remaining 4 use case flows",
                "Schedule Brand review for persona guidelines",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "summary": "Internal HR agent spec completed; awaiting security review",
            "details": (
                "Full agent specification for internal HR use cases: PTO queries, "
                "benefits enrollment guidance, policy lookups. Data access scope "
                "defined. Security review checklist submitted to InfoSec Feb 10."
            ),
            "status_at": "at_risk",
            "progress_percentage": 50,
            "blockers": [
                "InfoSec review queue backlogged; estimated 3-week wait",
                "Brand persona sign-off still pending",
            ],
            "next_steps": [
                "Follow up with InfoSec on review timeline",
                "Escalate Brand delay to Tamara if unresolved by Feb 28",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
    ],
    "Governance Alignment": [
        {
            "summary": "AI Usage Policy v0.3 blocked at Legal review; third week of review",
            "details": (
                "Legal team raised concerns about liability language in Section 4.2 "
                "and data retention clauses in Section 7. Two rounds of revision "
                "completed. Waiting for Legal to schedule follow-up meeting."
            ),
            "status_at": "blocked",
            "progress_percentage": 25,
            "blockers": [
                "Legal review of AI Usage Policy stalled for 3+ weeks",
                "Compliance team awaiting Legal sign-off before starting their review",
            ],
            "next_steps": [
                "Tamara to escalate to Legal VP by March 1",
                "Prepare redlined policy with alternative liability language",
            ],
            "created_by_sso_id": "tamara.k@wnco.com",
        },
        {
            "summary": "Model approval workflow designed; awaiting governance board meeting",
            "details": (
                "Model approval checklist and workflow diagram completed. Governance "
                "board meeting requested for March 15 to present the framework. "
                "Risk framework draft ready for review."
            ),
            "status_at": "blocked",
            "progress_percentage": 30,
            "blockers": ["Governance board meeting not yet confirmed on calendar"],
            "next_steps": [
                "Confirm governance board meeting date",
                "Distribute risk framework draft for async pre-read",
            ],
            "created_by_sso_id": "tamara.k@wnco.com",
        },
    ],
    "AgentOps": [
        {
            "summary": "CloudWatch dashboards live for Phase 1 agents; on-call rotation defined",
            "details": (
                "Operational dashboards deployed: latency P50/P95/P99, error rates, "
                "agent utilization, escalation rates. On-call rotation finalized with "
                "6-person team. Incident runbooks drafted for top 10 failure modes."
            ),
            "status_at": "active",
            "progress_percentage": 50,
            "blockers": [],
            "next_steps": [
                "Complete remaining 5 incident runbooks",
                "Conduct first game day exercise March 20",
            ],
            "created_by_sso_id": "isaac.r@wnco.com",
        },
        {
            "summary": "SLA targets defined and baseline metrics collected",
            "details": (
                "SLA targets agreed: 99.5% uptime, <2s P95 latency, <1% error rate. "
                "Two weeks of baseline data collected from staging environment. "
                "Alerting thresholds set at 80% of SLA limits."
            ),
            "status_at": "active",
            "progress_percentage": 60,
            "blockers": [],
            "next_steps": [
                "Validate SLAs hold under load test (scheduled March 12)",
                "Publish SLA dashboard link to leadership",
            ],
            "created_by_sso_id": "isaac.r@wnco.com",
        },
        {
            "summary": "Deployment pipeline integrated with GitHub Actions and ECS",
            "details": (
                "CI/CD pipeline live: lint, test, build, push to ECR, deploy to ECS "
                "staging. Blue/green deployment configured. Rollback procedure tested "
                "and documented. Production deployment pending governance sign-off."
            ),
            "status_at": "active",
            "progress_percentage": 70,
            "blockers": [
                "Production deployment gated on Governance Alignment completion"
            ],
            "next_steps": [
                "Complete production deployment checklist",
                "Schedule production deploy rehearsal",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
    ],
    "Platform": [
        {
            "summary": "API gateway live with SWA SSO integration; rate limiting configured",
            "details": (
                "API Gateway deployed behind CloudFront. SWA SAML SSO integrated "
                "and tested with 10 pilot users. JWT issuance and refresh flows "
                "working. Rate limiting set at 100 req/min per user."
            ),
            "status_at": "active",
            "progress_percentage": 65,
            "blockers": [],
            "next_steps": [
                "Expand SSO pilot to 50 users",
                "Complete penetration test of auth flows",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "summary": "Model routing layer deployed; Anthropic SDK integrated",
            "details": (
                "Model routing service handles request dispatch, retry logic, and "
                "fallback behavior. Anthropic Claude API integrated with structured "
                "output validation. Prompt versioning system implemented."
            ),
            "status_at": "active",
            "progress_percentage": 75,
            "blockers": [],
            "next_steps": [
                "Add model cost tracking to routing layer",
                "Implement A/B testing hooks for prompt variants",
            ],
            "created_by_sso_id": "alex.m@wnco.com",
        },
    ],
}

SEED_MILESTONES = {
    "Change Management": [
        {
            "title": "Stakeholder Alignment Complete (All Departments)",
            "description": "All department leads have attended kick-off session and signed off on CM plan.",
            "status": MilestoneStatus.IN_PROGRESS,
            "target_date": date(2026, 3, 14),
            "priority": Priority.HIGH,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "Training Vendor Contracted",
            "description": "Vendor selected, contract signed, and content calendar locked.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 3, 28),
            "priority": Priority.HIGH,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "Pilot Training Cohort Completed",
            "description": "25-person pilot cohort completes training; NPS score >= 70.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 4, 25),
            "priority": Priority.MEDIUM,
            "created_by_sso_id": "tamara.k@wnco.com",
        },
    ],
    "Agent Design": [
        {
            "title": "All Customer Use Case Flows Approved",
            "description": "12 conversation flows reviewed by Customer Service SMEs and approved.",
            "status": MilestoneStatus.IN_PROGRESS,
            "target_date": date(2026, 3, 31),
            "priority": Priority.CRITICAL,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "Brand Persona Guidelines Published",
            "description": "Official Waypoint agent persona guide approved by Brand team.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 3, 7),
            "priority": Priority.HIGH,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "InfoSec Sign-off on HR Agent Data Scope",
            "description": "InfoSec completes review and approves data access scope for internal HR agent.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 4, 4),
            "priority": Priority.HIGH,
            "created_by_sso_id": "alex.m@wnco.com",
        },
    ],
    "Governance Alignment": [
        {
            "title": "AI Usage Policy Approved by Legal",
            "description": "Legal team signs off on AI Usage Policy v1.0 with no open items.",
            "status": MilestoneStatus.MISSED,
            "target_date": date(2026, 2, 28),
            "priority": Priority.CRITICAL,
            "created_by_sso_id": "tamara.k@wnco.com",
        },
        {
            "title": "Governance Board Framework Presentation",
            "description": "Model approval workflow and risk framework presented to governance board.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 3, 15),
            "priority": Priority.CRITICAL,
            "created_by_sso_id": "tamara.k@wnco.com",
        },
        {
            "title": "Compliance Review Complete",
            "description": "SWA Compliance team completes review of Waypoint data handling standards.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 3, 31),
            "priority": Priority.HIGH,
            "created_by_sso_id": "tamara.k@wnco.com",
        },
    ],
    "AgentOps": [
        {
            "title": "All Incident Runbooks Published",
            "description": "15 incident runbooks covering top failure modes reviewed and published.",
            "status": MilestoneStatus.IN_PROGRESS,
            "target_date": date(2026, 3, 14),
            "priority": Priority.HIGH,
            "created_by_sso_id": "isaac.r@wnco.com",
        },
        {
            "title": "Game Day Exercise Completed",
            "description": "Full failure injection game day conducted; no P1 gaps identified.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 3, 21),
            "priority": Priority.MEDIUM,
            "created_by_sso_id": "isaac.r@wnco.com",
        },
        {
            "title": "Production Deployment Live",
            "description": "Phase 1 agents deployed to production; SLAs met for first 7 days.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 4, 30),
            "priority": Priority.CRITICAL,
            "created_by_sso_id": "isaac.r@wnco.com",
        },
    ],
    "Platform": [
        {
            "title": "SSO Pilot Expanded to 50 Users",
            "description": "50 internal users authenticated via SWA SSO with zero auth failures.",
            "status": MilestoneStatus.IN_PROGRESS,
            "target_date": date(2026, 3, 14),
            "priority": Priority.HIGH,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "Penetration Test Passed",
            "description": "Third-party pen test completed with no critical or high findings open.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 4, 11),
            "priority": Priority.CRITICAL,
            "created_by_sso_id": "alex.m@wnco.com",
        },
        {
            "title": "Model Cost Tracking Dashboard Live",
            "description": "Per-agent, per-workstream model cost visible in CloudWatch dashboard.",
            "status": MilestoneStatus.PLANNED,
            "target_date": date(2026, 4, 25),
            "priority": Priority.MEDIUM,
            "created_by_sso_id": "alex.m@wnco.com",
        },
    ],
}

SEED_RISK_FLAGS = [
    {
        "workstream_name": "Governance Alignment",
        "risk_type": RiskType.SCHEDULE_DELAY,
        "severity": Severity.CRITICAL,
        "title": "Legal review of AI Usage Policy stalled 3+ weeks",
        "description": (
            "AI Usage Policy v0.3 has been in Legal review for over three weeks "
            "with no resolution. Compliance review is gated on Legal sign-off, "
            "creating a cascade delay across all workstreams that require "
            "governance approval before production deployment."
        ),
        "mitigation_plan": (
            "Tamara to escalate to Legal VP by March 1. Prepare alternative "
            "liability language options to unblock the review. If unresolved by "
            "March 7, escalate to CTO."
        ),
        "is_active": True,
        "detected_by": DetectedBy.MANUAL,
        "flagged_by_sso_id": "tamara.k@wnco.com",
    },
    {
        "workstream_name": "Agent Design",
        "risk_type": RiskType.DEPENDENCY_RISK,
        "severity": Severity.HIGH,
        "title": "Brand persona sign-off delayed 3 weeks; blocking agent launch",
        "description": (
            "Brand team has not yet approved the Waypoint agent persona guidelines. "
            "This blocks finalization of all customer-facing conversation flows "
            "and delays the Agent Design milestone by at least 3 weeks. "
            "Risk of missing Phase 1 launch date if not resolved by Feb 28."
        ),
        "mitigation_plan": (
            "Schedule dedicated Brand review session this week. Alex to escalate "
            "to Brand Director if meeting not confirmed by Feb 25. Prepare "
            "interim persona guidelines that can be used for internal agents "
            "while customer-facing guidelines are finalized."
        ),
        "is_active": True,
        "detected_by": DetectedBy.MANUAL,
        "flagged_by_sso_id": "alex.m@wnco.com",
    },
]


# ---------------------------------------------------------------------------
# Seeding functions
# ---------------------------------------------------------------------------


def _seed_users(db: Session) -> dict[str, User]:
    """Upsert seed users and return a map of sso_id -> User."""
    user_map: dict[str, User] = {}
    for data in SEED_USERS:
        existing = db.query(User).filter(User.sso_id == data["sso_id"]).first()
        if existing:
            user_map[data["sso_id"]] = existing
            logger.info("User already exists: %s", data["sso_id"])
        else:
            user = User(
                id=uuid.uuid4(),
                sso_id=data["sso_id"],
                email=data["email"],
                name=data["name"],
                role=data["role"],
                assigned_workstreams=[],
                is_active=data["is_active"],
            )
            db.add(user)
            db.flush()
            user_map[data["sso_id"]] = user
            logger.info("Created user: %s", data["sso_id"])
    return user_map


def _seed_workstreams(
    db: Session, user_map: dict[str, User]
) -> dict[str, Workstream]:
    """Upsert seed workstreams and return a map of name -> Workstream."""
    workstream_map: dict[str, Workstream] = {}
    for data in SEED_WORKSTREAMS:
        existing = db.query(Workstream).filter(Workstream.name == data["name"]).first()
        if existing:
            workstream_map[data["name"]] = existing
            logger.info("Workstream already exists: %s", data["name"])
        else:
            owner = user_map.get(data["owner_sso_id"])
            workstream = Workstream(
                id=uuid.uuid4(),
                name=data["name"],
                description=data["description"],
                owner_id=owner.id if owner else None,
                status=data["status"],
                phase=data["phase"],
                start_date=data["start_date"],
                target_completion_date=data["target_completion_date"],
                current_health=data["current_health"],
                metadata_=None,
            )
            db.add(workstream)
            db.flush()
            workstream_map[data["name"]] = workstream
            logger.info("Created workstream: %s", data["name"])
    return workstream_map


def _seed_status_entries(
    db: Session,
    workstream_map: dict[str, Workstream],
    user_map: dict[str, User],
) -> None:
    """Insert seed status entries, skipping workstreams that already have entries."""
    for workstream_name, entries in SEED_STATUS_ENTRIES.items():
        workstream = workstream_map.get(workstream_name)
        if not workstream:
            logger.warning("Workstream not found for status entries: %s", workstream_name)
            continue

        existing_count = (
            db.query(StatusEntry)
            .filter(StatusEntry.workstream_id == workstream.id)
            .count()
        )
        if existing_count > 0:
            logger.info(
                "Status entries already exist for workstream: %s", workstream_name
            )
            continue

        for entry_data in entries:
            creator = user_map.get(entry_data["created_by_sso_id"])
            entry = StatusEntry(
                id=uuid.uuid4(),
                workstream_id=workstream.id,
                summary=entry_data["summary"],
                details=entry_data["details"],
                status_at=entry_data["status_at"],
                progress_percentage=entry_data["progress_percentage"],
                blockers=entry_data["blockers"],
                next_steps=entry_data["next_steps"],
                created_by_id=creator.id if creator else None,
            )
            db.add(entry)
        logger.info("Created %d status entries for: %s", len(entries), workstream_name)


def _seed_milestones(
    db: Session,
    workstream_map: dict[str, Workstream],
    user_map: dict[str, User],
) -> None:
    """Insert seed milestones, skipping workstreams that already have milestones."""
    for workstream_name, milestones in SEED_MILESTONES.items():
        workstream = workstream_map.get(workstream_name)
        if not workstream:
            logger.warning("Workstream not found for milestones: %s", workstream_name)
            continue

        existing_count = (
            db.query(Milestone)
            .filter(Milestone.workstream_id == workstream.id)
            .count()
        )
        if existing_count > 0:
            logger.info("Milestones already exist for workstream: %s", workstream_name)
            continue

        for m_data in milestones:
            creator = user_map.get(m_data["created_by_sso_id"])
            milestone = Milestone(
                id=uuid.uuid4(),
                workstream_id=workstream.id,
                title=m_data["title"],
                description=m_data["description"],
                status=m_data["status"],
                target_date=m_data["target_date"],
                priority=m_data["priority"],
                dependencies=[],
                created_by_id=creator.id if creator else None,
            )
            db.add(milestone)
        logger.info("Created %d milestones for: %s", len(milestones), workstream_name)


def _seed_risk_flags(
    db: Session,
    workstream_map: dict[str, Workstream],
    user_map: dict[str, User],
) -> None:
    """Insert seed risk flags, skipping by title+workstream if they already exist."""
    for flag_data in SEED_RISK_FLAGS:
        workstream = workstream_map.get(flag_data["workstream_name"])
        if not workstream:
            logger.warning(
                "Workstream not found for risk flag: %s", flag_data["workstream_name"]
            )
            continue

        existing = (
            db.query(RiskFlag)
            .filter(
                RiskFlag.workstream_id == workstream.id,
                RiskFlag.title == flag_data["title"],
            )
            .first()
        )
        if existing:
            logger.info("Risk flag already exists: %s", flag_data["title"])
            continue

        flagged_by = user_map.get(flag_data["flagged_by_sso_id"])
        risk = RiskFlag(
            id=uuid.uuid4(),
            workstream_id=workstream.id,
            risk_type=flag_data["risk_type"],
            severity=flag_data["severity"],
            title=flag_data["title"],
            description=flag_data["description"],
            mitigation_plan=flag_data["mitigation_plan"],
            is_active=flag_data["is_active"],
            detected_by=flag_data["detected_by"],
            flagged_by_id=flagged_by.id if flagged_by else None,
        )
        db.add(risk)
        logger.info("Created risk flag: %s", flag_data["title"])


def seed(db: Session) -> None:
    """Seed all dev data within a single transaction."""
    logger.info("Starting seed run...")

    user_map = _seed_users(db)
    workstream_map = _seed_workstreams(db, user_map)
    _seed_status_entries(db, workstream_map, user_map)
    _seed_milestones(db, workstream_map, user_map)
    _seed_risk_flags(db, workstream_map, user_map)

    db.commit()
    logger.info("Seed complete.")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    # Ensure all tables exist before seeding (safe to call on an already-created schema)
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        seed(db)
    except Exception:
        db.rollback()
        logger.exception("Seed failed; transaction rolled back")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
