# Boiler 4.0: Enterprise-Grade Project Framework

Boiler 4.0 is a merged framework combining ECC's runtime infrastructure with Boiler 3.0's governance model. It enables production-grade AI-assisted development with mandatory requirement conformance, explicit task routing, and comprehensive audit trails.

## What is Boiler 4.0?

**Boiler 4.0 solves the core problem:** AI-assisted development without governance becomes a drift machine. Requirements change silently. Features are partial. Nobody knows why decisions were made. Conformance breaks down.

Boiler 4.0 enforces three non-negotiable disciplines:

1. **Routing-First Execution:** Every task flows through agent-router for scope validation and queue management
2. **100% Requirement Conformance:** Code traces to explicit acceptance criteria; no work happens without it
3. **Comprehensive Audit:** Every decision is logged with justification; frozen files protect core infrastructure

The result: teams ship faster because they're not constantly fixing ambiguous requirements or partial features. Stakeholders trust the output because it's validated against explicit criteria.

## Quick Start

### 1. Initialize Project from Template

```bash
# Clone or copy Boiler 4.0 template
cp -r Boiler-4.0-Template/ my-project

# Install dependencies
cd my-project
npm install

# Create initial task queue
touch .task-queue.json
```

### 2. Configure for Your Project

Edit `/CLAUDE.md` and replace template variables:

This project has been pre-configured for the **Waypoint Visibility Dashboard**:
- **Project:** Waypoint Visibility Dashboard
- **Description:** Cross-workstream visibility dashboard for SWA Waypoint program
- **Target Users:** Tamara (skip-level leader), Waypoint leadership, workstream leads

Create initial design documents in `./docs/`:

- `01-ARCHITECTURE.md`: System design and component boundaries
- `02-DATABASE-SCHEMA.md`: Table structure and migrations
- `03-API-SPECIFICATION.md`: RESTful or GraphQL spec
- `04-FRONTEND-ARCHITECTURE.md`: Component structure and state management
- `05-INTEGRATION-PATTERNS.md`: External service integrations
- `06-SECURITY-REQUIREMENTS.md`: Auth, encryption, compliance
- `07-PERFORMANCE-TARGETS.md`: Latency SLOs and scalability targets
- `08-TESTING-STRATEGY.md`: Test coverage and CI/CD integration
- `09-DEPLOYMENT-PROCESS.md`: Release pipeline and rollback
- `10-INCIDENT-RESPONSE.md`: Alerting and runbooks

### 3. Set Governance Mode

```bash
# Production mode (strict conformance)
export BOILER_MODE=strict

# Rapid iteration mode (conformance is advisory)
export BOILER_MODE=lean
```

Update `.claude/settings.json` if you want the mode to persist:

```json
{
  "boilerMode": "strict"
}
```

### 4. Start First Task

Create entry in `.task-queue.json`:

```json
{
  "id": "first-task-001",
  "requirement": "Implement user authentication with JWT",
  "scope": ["src/auth", "db/schema"],
  "assigned_agent": "implementation-agent",
  "status": "queued",
  "acceptance_criteria": [
    "POST /auth/login accepts email and password",
    "Returns JWT token valid for 15 minutes",
    "Rejects invalid credentials with 401",
    "Validates token on protected endpoints",
    "Logs failed attempts with timestamp and IP"
  ],
  "design_docs": ["03-API-SPECIFICATION.md", "06-SECURITY-REQUIREMENTS.md"],
  "frozen_files": []
}
```

Prompt Claude Code with: "Execute task first-task-001"

The agent-router will:
1. Verify task is in queue
2. Read required design documents
3. Check frozen files are protected
4. Route to implementation-agent
5. Run conformance validator on completion
6. Get validation-agent sign-off before marking done

## Directory Structure

```
my-project/
├── CLAUDE.md                          # Project brain (frozen)
├── README.md                          # This file
├── package.json                       # Dependencies (frozen)
├── .gitignore                         # VCS rules (frozen)
├── .task-queue.json                   # Queued work (source of truth)
├── .audit-logs/                       # Decision audit trail
│
├── .claude/
│   ├── settings.json                  # Hook config, agents, rules (frozen)
│   └── project-preferences.md         # Conformance rules (frozen)
│
├── .claude-plugin/
│   └── plugin.json                    # Plugin manifest (frozen)
│
├── agents/                            # Agent implementations
│   ├── agent-router.js
│   ├── requirements-agent.js
│   ├── implementation-agent.js
│   ├── validation-agent.js
│   ├── documentation-agent.js
│   └── integration-agent.js
│
├── hooks/                             # ECC hook handlers
│   ├── user-prompt-submit.js
│   ├── post-tool-use.js
│   ├── subagent-start.js
│   ├── subagent-stop.js
│   ├── task-completed.js
│   └── teammate-idle.js
│
├── skills/                            # Claude Code skills
│   ├── requirement-validator.js
│   ├── conformance-auditor.js
│   ├── frozen-file-protector.js
│   ├── design-doc-validator.js
│   ├── task-queue-checker.js
│   └── audit-logger.js
│
├── commands/                          # CLI commands
│   ├── run-task.js
│   ├── list-tasks.js
│   ├── validate-conformance.js
│   └── audit-trail.js
│
├── src/                               # Application source code
│   ├── index.js
│   ├── server.js
│   └── ... (organized per 01-ARCHITECTURE.md)
│
├── tests/                             # Test suite
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── db/                                # Database
│   ├── migrations/                    # Schema changes
│   ├── schema.sql                     # Current schema
│   └── seed.sql                       # Test data
│
├── integrations/                      # Third-party service clients
│   ├── stripe-client.js
│   ├── twilio-client.js
│   └── ... (per 05-INTEGRATION-PATTERNS.md)
│
└── docs/                              # Design documents
    ├── 01-ARCHITECTURE.md
    ├── 02-DATABASE-SCHEMA.md
    ├── 03-API-SPECIFICATION.md
    ├── 04-FRONTEND-ARCHITECTURE.md
    ├── 05-INTEGRATION-PATTERNS.md
    ├── 06-SECURITY-REQUIREMENTS.md
    ├── 07-PERFORMANCE-TARGETS.md
    ├── 08-TESTING-STRATEGY.md
    ├── 09-DEPLOYMENT-PROCESS.md
    ├── 10-INCIDENT-RESPONSE.md
    └── DECISION-RECORDS/              # Architectural decisions
        ├── 0001-use-jwt-for-auth.md
        ├── 0002-async-job-queue.md
        └── ...
```

## Governance Mode Toggle

Boiler 4.0 supports two modes:

### BOILER_MODE=strict (Production)

Enforcement is maximum. All requirements must have explicit acceptance criteria before work begins. Task queue is mandatory. Conformance failures halt execution. Frozen files are protected.

**Use for:** Production systems, enterprise deployments, regulatory compliance, external-facing products.

**Behavior:**
- Requirements-agent rejects incomplete specifications
- Implementation-agent reads all design docs before coding
- Validation-agent enforces acceptance criteria checklist
- Frozen files cannot be modified
- Task queue is the source of truth
- Every decision is audited

### BOILER_MODE=lean (Rapid Iteration)

Enforcement is advisory. Requirements can be implicit if intent is clear. Task queue is optional. Conformance check suggests improvements but doesn't block. Frozen files can be modified with notification.

**Use for:** Proof-of-concepts, internal tools, early product development, experimentation.

**Behavior:**
- Implicit requirements are acceptable if context is clear
- Design documents can be created post-hoc
- Conformance failures generate warnings, not blocks
- Frozen files still protected but notification goes to team
- Developer judgment is trusted for scope decisions
- Vertical slice rule and security requirements still mandatory

**Lean Mode Safety Guardrails:** Even in lean mode, mock data in production code is forbidden. Security requirements are enforced. Vertical slice rule is mandatory. Frozen files (CLAUDE.md, settings.json) cannot be modified.

## Workflow After Initialization

### Day 1: Foundation
1. Fill in CLAUDE.md project details (name, description, users)
2. Write first three design documents: 01-ARCHITECTURE, 02-DATABASE-SCHEMA, 03-API-SPECIFICATION
3. Create first task in .task-queue.json with clear acceptance criteria
4. Set BOILER_MODE=strict for production work

### Ongoing: Task Execution Loop
1. **Clarification Phase** (requirements-agent if needed): Requirements-agent reads task, validates acceptance criteria, requests clarification if anything is vague
2. **Design Phase** (usually synchronous): If design docs don't cover the task, documentation-agent creates them
3. **Implementation Phase** (implementation-agent): Code the feature, reference design docs, keep audit trail
4. **Validation Phase** (validation-agent): Run acceptance criteria checklist, audit conformance, sign off
5. **Integration Phase** (if applicable): Integration-agent connects external services
6. **Mark Complete**: Update .task-queue.json status to "complete", move to next task

### Hooks Automate Governance

ECC hooks fire at key events:

- **UserPromptSubmit**: Routes your request through agent-router → task queue → agent assignment
- **PostToolUse**: Validates tool output against acceptance criteria
- **SubagentStart**: Ensures agent read CLAUDE.md and design docs
- **SubagentStop**: Collects outcome, runs conformance check, updates audit log
- **TaskCompleted**: Final validation; task is not marked complete until criteria pass
- **TeammateIdle**: Alerts if backlog has items waiting

These hooks are defined in `.claude/settings.json` and implemented in `./hooks/`.

## Frozen Files

These files cannot be modified without formal process:

- `CLAUDE.md`: Project brain. Update only via governance review.
- `.claude/settings.json`: Hook and agent configuration. Update only when agents or hooks are added/removed.
- `.claude/project-preferences.md`: Conformance rules. Update only via decision record.
- `.claude-plugin/plugin.json`: Plugin manifest. Update only when agents are enumerated.
- `package.json`: Dependencies. Update only via dependency review.
- `.gitignore`: Version control. Update only when new patterns are needed.

To modify a frozen file:
1. Create a decision record in `./docs/DECISION-RECORDS/`
2. Route through validation-agent for conformance review
3. Update audit trail
4. Get explicit approval before change

## Key Commands

```bash
# Run a specific task from queue
npm run task:run -- first-task-001

# List all tasks
npm run task:list

# Validate conformance of completed work
npm run conformance:check

# View audit trail
npm run audit:trail

# Create new design document
npm run docs:create -- 01-ARCHITECTURE

# Initialize from template
npm run template:init -- "My Project" "Project description" "Target users"
```

## Requirement Conformance: The Core Discipline

Every task must have three things before implementation:

1. **Acceptance Criteria** (specific, measurable, testable)
   - "Returns 200 with user object when email exists" (good)
   - "User lookup works" (bad)

2. **Design Document References** (which docs to read before coding)
   - "Read 03-API-SPECIFICATION, 06-SECURITY-REQUIREMENTS before starting"

3. **Scope Boundaries** (which files/layers affected)
   - "Modifies: src/auth/**, db/schema/users, tests/auth/**"

If any of these is missing, the task is rejected and returned for clarification.

## Integration with Claude Code

Boiler 4.0 is built for Claude Code + ECC 1.8+. When you prompt Claude:

```
Execute task-001 from queue
```

Claude reads:
1. `.task-queue.json` for the task definition
2. `CLAUDE.md` for project brain and routing rules
3. `.claude/project-preferences.md` for conformance rules
4. Referenced design documents from the task
5. `.claude/settings.json` for agent and hook configuration

Then it executes through agent-router, which ensures:
- Task is real (in queue)
- Scope is valid (no frozen file conflicts)
- Design docs are available
- Correct agent is assigned
- Hooks fire at each stage
- Conformance is validated before sign-off

## Support and Debugging

**Task is rejected with "missing acceptance criteria":**
- The requirement is vague
- Requirements-agent is asking for clarification
- Reword acceptance criteria as specific, measurable outcomes

**Conformance-auditor says "code doesn't match design doc":**
- Implementation diverged from what 01-ARCHITECTURE or 03-API-SPECIFICATION prescribe
- Update design doc or fix code, then revalidate

**Frozen file modification was blocked:**
- You tried to change CLAUDE.md, settings.json, or another protected file
- Create a decision record explaining why
- Route to validation-agent for approval

**Task queue is out of sync:**
- Check `.task-queue.json` for conflicting or completed tasks
- Update status to "complete" for done work
- Conformance-auditor checks consistency on next task start

## Philosophy

Boiler 4.0 is built on one principle: **Ship faster by conforming strictly to requirements, not by skipping steps.**

When requirements are explicit and conformance is automatic, you spend less time:
- Arguing about what "done" means
- Fixing partial features
- Debugging misaligned expectations
- Refactoring code that diverged from design

You spend more time:
- Shipping working features
- Learning from validated decisions
- Building trust with stakeholders
- Compounding on solid architecture

That's the Boiler 4.0 trade-off. It works at scale.

## Next Steps

1. Copy this template to your project directory
2. Edit CLAUDE.md with your project details
3. Create your first three design documents
4. Queue your first task with clear acceptance criteria
5. Prompt Claude Code: "Execute task-001 from queue"
6. Watch the routing, validation, and conformance happen automatically

Welcome to Boiler 4.0.
