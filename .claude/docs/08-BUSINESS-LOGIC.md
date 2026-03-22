# Waypoint Visibility Dashboard - Business Logic

## State Machines

### Workstream Lifecycle

```
ACTIVE
  ├─ (user sets status) ─→ AT_RISK
  ├─ (user sets status) ─→ BLOCKED
  └─ (user sets status, progress=100%) ─→ COMPLETE

AT_RISK
  ├─ (mitigation plan shows progress) ─→ ACTIVE
  ├─ (blocker unresolved, escalates) ─→ BLOCKED
  └─ (target date met, progress=100%) ─→ COMPLETE

BLOCKED
  ├─ (blocker resolved) ─→ AT_RISK
  └─ (force-complete by admin) ─→ COMPLETE

COMPLETE (terminal state)
  └─ (cannot revert; readonly)
```

**Automatic transitions**:
- If progress_percentage >= 100% AND no active blockers → suggest COMPLETE (user confirms)
- If target_date < today AND progress < 100% → flag AT_RISK (automated risk detection)

### Milestone Lifecycle

```
PLANNED
  └─ (start work) ─→ IN_PROGRESS

IN_PROGRESS
  ├─ (work complete, tests pass) ─→ COMPLETE
  └─ (missed target_date, still in progress) ─→ MISSED

COMPLETE (terminal state)
  └─ (cannot revert)

MISSED (terminal state)
  └─ (cannot revert; post-mortem analysis only)
```

**Auto-transitions**:
- If target_date < today AND status IN_PROGRESS → flag as "overdue" (visual warning, not auto-state change)
- If target_date < today AND status PLANNED → flag as "missed" (visual warning)

**Manual transitions only** (cannot auto-complete):
- Milestone must be explicitly marked COMPLETE by lead or admin
- Prevents false completion records

### Risk Flag Lifecycle

```
ACTIVE (is_active=true)
  ├─ (issue resolved, mitigation plan executed) ─→ RESOLVED (is_active=false, resolved_at=now())
  └─ (issue escalates, severity increases) ─→ CRITICAL (severity='critical', notify)

RESOLVED (is_active=false, terminal state)
  └─ (cannot revert; keep for audit)
```

**Automatic transitions**:
- If risk.severity='critical' AND risk.is_active=true → send Slack alert to Tamara + workstream owner
- If new status entry doesn't mention blocker → auto-resolve related ACTIVE risk flags (optional, can disable)

## Health Score Calculation

**Workstream Health** (green/yellow/red) calculated based on:

```
score = (progress_weight * progress_score) +
        (schedule_weight * schedule_score) +
        (risk_weight * risk_score) +
        (blocker_weight * blocker_score)

Weights:
  progress_weight: 0.25
  schedule_weight: 0.25
  risk_weight: 0.25
  blocker_weight: 0.25

progress_score:
  >= 80%: 1.0 (green)
  50-79%: 0.5 (yellow)
  < 50%: 0.0 (red)

schedule_score:
  days_remaining > 25% of duration: 1.0
  days_remaining 10-25%: 0.5
  days_remaining < 10% or past deadline: 0.0

risk_score:
  0 active risks: 1.0
  1-2 risks (any severity): 0.7
  3+ risks OR any critical: 0.0

blocker_score:
  0 active blockers: 1.0
  1 blocker: 0.5
  2+ blockers: 0.0

Final score:
  >= 0.75: GREEN
  0.5-0.74: YELLOW
  < 0.5: RED
```

**Refresh cadence**: On every status entry + daily at 7am EST (for schedule drift)

## Milestone Miss Prediction (Claude-powered)

Triggered daily at 8am EST for milestones with target_date <= 30 days away.

Claude analyzes:
- Days remaining vs. workstream progress velocity
- Milestone dependencies (are blockers complete?)
- Historical completion rate for similar milestones

Returns: `miss_probability` (0.0-1.0)

**Action triggers**:
- If miss_probability > 0.7 → flag milestone as "At Risk", notify lead
- If miss_probability > 0.9 → escalate to Tamara, send Slack alert

## Notification Events

| Event | Trigger | Recipients | Channel | Retry |
|-------|---------|-----------|---------|-------|
| **Risk Flagged (Critical)** | New critical risk created OR auto-detected | Workstream lead, Tamara | Slack, Email | 3x, exp backoff |
| **Risk Resolved** | Risk set to is_active=false | Workstream lead, risk creator | Slack | 3x |
| **Milestone Overdue** | target_date < today AND status != COMPLETE | Workstream lead | Email | 1x daily until resolved |
| **Milestone At Risk** | Claude predicts miss_probability > 0.7 | Workstream lead | Email, Slack | 1x daily |
| **Workstream Status Change** | User updates workstream.status | All assigned users | Email digest | - |
| **Daily Executive Summary** | 7am EST | Tamara | Email | - |
| **Weekly Risk Report** | Monday 9am EST | Tamara + all leads | Email | - |
| **New Status Entry** | Lead posts update | Subscribed users (optional) | Email | - |

**Email Templates**:
- risk_critical_alert.html
- risk_resolved_notification.html
- milestone_overdue_warning.html
- daily_executive_summary.html
- weekly_risk_report.html

**Slack Integration**:
- Critical alerts post to #waypoint-alerts
- Milestone warnings post to #waypoint-milestones (optional channel per workstream)
