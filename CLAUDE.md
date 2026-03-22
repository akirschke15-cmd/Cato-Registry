# Waypoint Visibility Dashboard: Boiler 4.0 Project Brain

**Framework:** Boiler 4.0 (ECC runtime + Boiler 3.0 governance)
**Project:** Waypoint Visibility Dashboard
**Description:** Cross-workstream visibility dashboard for Southwest Airlines' Waypoint program, providing AI-assisted status aggregation across Change Management, Agent Design, Governance Alignment, Ops/AgentOps, and Platform workstreams
**Target Users:** Tamara (skip-level leader), Waypoint leadership, workstream leads
**BOILER_MODE:** `strict` (production)

---

## Governance Mode

Two modes control how strictly requirements are enforced:

**BOILER_MODE=strict** (production, default)
- All requirements must have explicit acceptance criteria
- No implementation without passing conformance check
- Task queue is mandatory; no parallel scope expansion
- Frozen files cannot be modified without written justification
- Design documents must be reviewed before code execution
- Vertical slice rule: complete feature from database to UI, no partial features

**BOILER_MODE=lean** (rapid iteration, internal only)
- Requirements can be implicit if intent is clear from context
- Conformance check is advisory, not blocking
- Task queue is optional for well-scoped work
- Frozen files can be modified with notification
- Design documents can be created post-hoc if time-critical
- Vertical slice rule still applies, but incremental validation is acceptable

To toggle: Set `BOILER_MODE` environment variable or update `.claude/settings.json` before agent startup.

---

## Mandatory Agent Routing Protocol

Every agent session follows this non-negotiable sequence. This is the core discipline that separates intentional work from drift.

### Pre-Flight (Every Session Start)

1. **Read** `.claude/project-preferences.md` for conformance rules
2. **Check** BOILER_MODE from environment or settings
3. **Load** `.claude/settings.json` for agent paths and hook handlers
4. **Verify** task queue exists and is current (if strict mode)
5. **Never** accept a task without routing it through `agent-router` first

### Hook Compliance (Event-Driven Gates)

When events fire, route through hooks before any action:

- **UserPromptSubmit**: Parse intent -> extract requirements -> check task queue -> route to appropriate agent
- **PostToolUse**: Validate output against acceptance criteria -> check conformance -> update audit log
- **SubagentStart**: Verify agent has read CLAUDE.md -> confirm scope boundaries -> check frozen files list
- **SubagentStop**: Collect outcomes -> run conformance validator -> log decisions
- **TaskCompleted**: Validate against original requirement -> update status -> mark frozen files
- **TeammateIdle**: Alert if task queue has pending items -> offer clarification

### Task Execution (Strict Phase)

1. **READ** only the design documents listed in section 6 (Design Documents)
2. **CREATE** only files explicitly listed in `.claude/settings.json` under `allowedCreations`
3. **MODIFY** only files not in FROZEN_FILES list (defined per project)
4. **VALIDATE** before reporting completion: does output match acceptance criteria?
5. **NEVER** expand scope, assume audience, or defer validation to "next sprint"

### Never-Do List

These are immediate stop conditions:

- Do not assume pricing, financials, or revenue numbers without explicit requirement
- Do not create design documents without approval from primary stakeholder
- Do not modify frozen files without written justification and conformance review
- Do not proceed if task queue shows conflicting priorities
- Do not generate mock data, placeholder content, or "sample" implementations
- Do not accept vague requirements; route back to clarification queue
- Do not skip acceptance criteria validation before marking task complete
- Do not merge conflicting agent outputs without explicit reconciliation

---

## What is Waypoint Visibility Dashboard

**Purpose:** Cross-workstream visibility dashboard for Southwest Airlines' Waypoint program, providing AI-assisted status aggregation across Change Management, Agent Design, Governance Alignment, Ops/AgentOps, and Platform workstreams

**Core Problem:** Tamara owns 4+ Waypoint workstreams and has no single-pane view of status, milestones, risks, and deliverables across all of them. She's tracking everything in her head across 9-10 streams.

**Success Metric:** Tamara can open one dashboard and see current status, upcoming milestones, risk flags, and blockers across all Waypoint workstreams without asking individual leads for updates.

**Non-Goals:** This is NOT a replacement for Jira/ServiceNow project management. It does NOT track individual developer tasks. It does NOT replace Kevin's evaluation dashboards or Grafana observability dashboards.

**User Segment:** Tamara (skip-level leader), Waypoint leadership, workstream leads

**Key Constraints:**
- Must deploy to SWA AWS environment (ECS/Lambda + S3/CloudFront)
- Must integrate with existing SWA authentication (SSO)
- Must not expose sensitive internal data outside authorized viewers
- Must be maintainable by Alex and Isaac without dedicated frontend resources
- Timeline: needs to show value within 2-3 weeks, not months

---

## Agent System: Boiler 4.0

Boiler 4.0 uses a routing-first architecture. All work flows through defined agents with explicit scope boundaries.

### Architecture Layers

**Routing Layer** (`agent-router`)
- Parses user intent from every prompt
- Matches to appropriate agent based on task type and scope
- Validates scope against frozen files and conformance rules
- Queues task if blocking conditions exist

**Execution Layer** (agents)
- `requirements-agent`: Clarification, acceptance criteria, scope verification
- `implementation-agent`: Code, infrastructure, schema changes
- `validation-agent`: Acceptance criteria check, conformance audit, sign-off
- `documentation-agent`: Design docs, decision records, runbooks
- `integration-agent`: External service connections, API clients, webhooks

**Conformance Layer** (validators)
- Requirement conformance checker
- Frozen file protection
- Design document reference validator
- Task queue consistency checker
- Hook execution auditor

### Task Queue Structure

Every task in Boiler 4.0 follows this structure:

```
id: unique identifier
requirement: original user ask or acceptance criteria
scope: files/domains affected
assigned_agent: primary agent responsible
status: queued | in-progress | blocked | complete
blocked_by: (if applicable) reason and resolution path
acceptance_criteria: specific, measurable validation rules
frozen_files: list of files that must not be modified
design_docs: required reading before execution
created_at: timestamp
completed_at: (if done)
audit_trail: all decisions and conformance checks
```

### Agent Settings

Agent configuration lives in `.claude/settings.json`:

```json
{
  "agents": {
    "requirements-agent": { "model": "claude-opus", "temperature": 0.3 },
    "implementation-agent": { "model": "claude-haiku", "temperature": 0.1 },
    "validation-agent": { "model": "claude-opus", "temperature": 0.2 },
    "documentation-agent": { "model": "claude-haiku", "temperature": 0.1 },
    "integration-agent": { "model": "claude-opus", "temperature": 0.2 }
  },
  "searchPaths": ["./agents", "./skills", "./hooks"],
  "boilerMode": "strict",
  "requirementConformance": true,
  "hookExecution": "mandatory"
}
```

---

## Task Execution Rules

Follow this sequence for every task:

### READ ONLY

These design documents are the source of truth. Read them before any implementation:

- `01-ARCHITECTURE.md`: System design -- FastAPI backend, React frontend, AWS deployment
- `02-DATA-MODELS.md`: Workstream schema, status entries, milestones, risk flags
- `03-API-CONTRACTS.md`: REST endpoints for workstream CRUD, status aggregation, AI summarization
- `04-COMPONENT-TREE.md`: React component hierarchy, SWA design tokens, page routes
- `05-AI-PIPELINE.md`: Claude API integration for AI-assisted status aggregation
- `06-IMPLEMENTATION-PLAN.md`: Phased delivery plan
- `07-SECURITY.md`: SWA SSO, encryption, authorization model
- `08-BUSINESS-LOGIC.md`: Workstream state machines, notification triggers, scoring
- `09-PROMPT-VALIDATION.md`: Prompts for AI status summarization, risk detection
- `10-TESTING.md`: pytest + React Testing Library strategy
- `11-EDGE-CASES.md`: Empty states, error handling, loading states
- `12-INTEGRATIONS.md`: AWS services, SWA SSO, notification channels

### CREATE ONLY

These files are approved for creation by implementation agents:

- Code files matching approved directory structure (see `.claude/settings.json`)
- Database migrations in `/db/migrations/`
- Test files in `/tests/` with corresponding source files
- Integration clients in `/integrations/`
- Hook scripts in `/hooks/`
- Agent definitions in `/agents/`

NEVER create files outside approved locations without explicit task queue entry.

### FROZEN FILES

These files cannot be modified except through formal process:

- `CLAUDE.md` (project brain, only updated via governance review)
- `project-preferences.md` (conformance rules, only updated via decision record)
- `plugin.json` (manifest, only updated when agents are added/removed)
- Core infrastructure files (identified per project in settings)
- Production configuration files

To modify a frozen file:
1. Create a decision record explaining why
2. Route through validation-agent for conformance check
3. Update audit trail
4. Get explicit approval before change

### VALIDATE Before Done

Before marking any task complete:

1. Re-read the original requirement from the task queue
2. Run each acceptance criterion as a checklist
3. If strict mode: verify frozen files were not touched
4. Check design document references are accurate
5. Confirm audit trail is complete
6. State what was delivered and where it lives
7. If validation fails, route back to task queue instead of marking complete

---

## Design Documents

These are the canonical source of truth for this project. They must be read before any implementation work. Create or maintain them via documentation-agent. Reference them by number in all task queue entries.

| Document | Purpose | Owner | Status |
|----------|---------|-------|--------|
| 01-ARCHITECTURE.md | FastAPI + React on AWS, component boundaries, data flow | Alex | draft |
| 02-DATA-MODELS.md | Workstream, milestone, status, risk schemas | Alex | draft |
| 03-API-CONTRACTS.md | REST endpoints, request/response formats | Alex | draft |
| 04-COMPONENT-TREE.md | React components, SWA design tokens, routes | Alex | draft |
| 05-AI-PIPELINE.md | Claude API for status aggregation and risk detection | Alex | draft |
| 06-IMPLEMENTATION-PLAN.md | 4-phase delivery plan | Alex | draft |
| 07-SECURITY.md | SWA SSO, encryption, RBAC | Alex | draft |
| 08-BUSINESS-LOGIC.md | Workstream state machines, notification logic | Alex | draft |
| 09-PROMPT-VALIDATION.md | AI summarization prompts, output schemas | Alex | draft |
| 10-TESTING.md | pytest + RTL, coverage targets, CI/CD | Alex | draft |
| 11-EDGE-CASES.md | Empty states, error handling, loading UX | Alex | draft |
| 12-INTEGRATIONS.md | AWS services, SWA SSO, email/Teams notifications | Alex | draft |

---

## Tech Stack & Preferences

**Language:** Python 3.11+ (backend), TypeScript 5.x (frontend)

**Runtime:** FastAPI on AWS ECS/Lambda behind API Gateway (backend), React 18 on S3/CloudFront (frontend)

**Key Dependencies:**
- Backend: FastAPI, SQLAlchemy, Alembic, boto3, anthropic SDK, pydantic
- Frontend: React 18, Vite, TanStack Query, Tailwind CSS, Recharts
- Infrastructure: AWS CDK or Terraform, CloudWatch, S3, CloudFront, API Gateway, ECS/Lambda

**Code Style:** ruff (Python), biome (TypeScript), strict type checking enabled

**Testing:** pytest (backend, 80%+ coverage), React Testing Library + Vitest (frontend)

**Deployment:** Docker containers on ECS (backend) or Lambda, S3/CloudFront (frontend)

**Observability:** CloudWatch logs + metrics, structured JSON logging

**Agent Preferences:**
- Implementation-agent uses Python conventions from 01-ARCHITECTURE.md
- Tests are written alongside code (TDD preference: yes for backend, no for frontend)
- Code comments explain "why", not "what"; assume expert reader
- No placeholder TODOs; defer to task queue instead
- Production-grade on first draft: no rough versions

---

## Session Behavior

- **Routing-first:** Every task is routed through agent-router before execution
- **Queue discipline:** Task queue is source of truth; off-queue work is not recognized
- **Conformance blocking:** In strict mode, conformance failures halt execution until resolved
- **Audit complete:** Every decision is logged with timestamp, agent, and justification
- **Frozen protection:** Automated check prevents modification of frozen files
- **Design-driven:** Code is generated from design documents, not created ad-hoc
- **Vertical slice:** Features go from database to UI in single task, never partial
- **Sign-off required:** Validation-agent must approve before task is marked complete

---

## Error Recovery

When something breaks or output doesn't match acceptance criteria:

1. Stop immediately: do not compound the error
2. State what went wrong and which acceptance criterion failed
3. Propose the fix and estimate effort
4. Route back to task queue with updated acceptance criteria
5. Execute only after requirements are re-confirmed

When you discover a gap in Boiler 4.0 itself (missing process, unclear role, broken hook):

1. Create a decision record with the issue
2. Route to requirements-agent for protocol update
3. Document the lesson learned in project-preferences.md
4. Update CLAUDE.md if the gap affects all projects
