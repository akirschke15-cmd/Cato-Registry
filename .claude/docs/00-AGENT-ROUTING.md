# Waypoint Visibility Dashboard - Agent Routing Map

## How This File Works

This maps every task in `00-TASK-QUEUE.md` to Boiler agents + skills.
When executing a task in Claude Code:

**Option A: Manual Invocation (Recommended)**
```
Use the {AGENT} agent to complete task {NUMBER}: {TITLE}
```

**Option B: Auto-Activation**
Task descriptions contain keywords that trigger auto-activation via `agent-rules.json`.

**Option C: Worktree Agents**
Each worktree gets a `.claude/` config that pins a specific agent set.

---

## Agent Assignment Table

### PHASE 0: Foundation

| Task | Title | Primary Agent | Secondary Agent | Skill | Phase |
|------|-------|--------------|----------------|-------|-------|
| 001 | Project Scaffolding | devops-engineer | typescript-expert | typescript-development | deployment |
<!-- Add your task-to-agent mappings here -->

### PHASE 1: Core Features

| Task | Title | Primary Agent | Secondary Agent | Skill | Phase |
|------|-------|--------------|----------------|-------|-------|
<!-- Add mappings -->

### PHASE 2: Advanced Features

| Task | Title | Primary Agent | Secondary Agent | Skill | Phase |
|------|-------|--------------|----------------|-------|-------|
<!-- Add mappings -->

### PHASE 3: Intelligence / Integration

| Task | Title | Primary Agent | Secondary Agent | Skill | Phase |
|------|-------|--------------|----------------|-------|-------|
<!-- Add mappings -->

### PHASE 4: Polish & Ship

| Task | Title | Primary Agent | Secondary Agent | Skill | Phase |
|------|-------|--------------|----------------|-------|-------|
<!-- Add mappings -->

---

## Worktree Strategy

<!--
Define your worktree assignments. Example:

| Worktree | Focus | Agents Pinned | Tasks |
|----------|-------|--------------|-------|
| main     | Foundation | devops-engineer, backend-engineer | 001-005 |
| ui       | Frontend   | frontend-engineer, ui-designer | 006-010 |
| api      | Backend    | backend-engineer, api-designer | 011-014 |
| ai       | AI Pipeline | backend-engineer, system-architect | 022-033 |
-->

---

## Agent Selection Guide

| When the task involves... | Use this agent |
|--------------------------|----------------|
| Project setup, Docker, CI/CD | devops-engineer |
| UI components, styling, React | frontend-engineer |
| API routes, DB queries, auth | backend-engineer |
| End-to-end features (UI-DB) | fullstack-engineer |
| System design decisions | system-architect |
| REST/GraphQL API design | api-designer |
| Design tokens, responsive layout | ui-designer |
| Code quality review | code-reviewer |
| Test strategy, test architecture | test-architect |
| Manual/automated QA | qa-engineer |
| Security review, OWASP | security-auditor |
| Documentation | technical-writer |
| Bug investigation | debugger |
| Performance tuning | performance-optimizer |
| Python-specific patterns | python-expert |
| TypeScript-specific patterns | typescript-expert |
| Terraform/IaC patterns | terraform-expert |
