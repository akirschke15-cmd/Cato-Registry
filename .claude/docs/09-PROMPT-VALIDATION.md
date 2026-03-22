# Waypoint Visibility Dashboard - Prompt Validation

## Prompt Templates

### 1. Executive Summary Generator

**Purpose**: Generate a 2-3 paragraph executive summary of workstream status across Waypoint program for Tamara (skip-level leader).

**Output schema** (Zod):
```typescript
const executiveSummarySchema = z.object({
  summary: z.string().describe("2-3 paragraph narrative summary"),
  key_risks: z.array(
    z.object({
      title: z.string(),
      severity: z.enum(["critical", "high", "medium"]),
      impact: z.string().describe("Why this matters to the program")
    })
  ).min(0).max(10),
  recommendations: z.array(z.string()).min(0).max(5),
  confidence_score: z.number().min(0).max(1).describe("Model confidence in analysis")
});
```

**System prompt**:
```
You are a program advisor for Southwest Airlines' Waypoint initiative.
Your role is to synthesize status updates from 5 concurrent workstreams and identify:
1. Overall program health and progress trajectory
2. Critical blockers that threaten milestones
3. Cross-workstream dependencies at risk
4. Recommendations for the skip-level leader to unblock progress

Be direct and data-driven. Avoid corporate jargon. Tailor recommendations for someone with deep technical knowledge who expects 5-minute reads.
```

**User prompt template**:
```
Analyze the following Waypoint workstream status and generate an executive summary:

WORKSTREAM DATA:
{
  workstreams: [
    {
      name: "string",
      owner: "string",
      status: "active|at_risk|blocked|complete",
      progress: "0-100 int",
      health: "green|yellow|red",
      target_date: "ISO 8601 date",
      latest_update: "string (summary of last status entry)",
      active_risks: [{ title, severity, description }],
      upcoming_milestones: [{ title, target_date, status }]
    }
    // ... up to 5 workstreams
  ],
  program_metadata: {
    total_progress: "0-100 int",
    days_remaining: "int",
    critical_path_milestone: "string (next hard deadline)"
  }
}

Format your response as JSON matching the output schema.
```

**Anti-injection guards**:
- Workstream names/descriptions: sanitized (no `<script>`, `{SYSTEM:`, etc.)
- User input stripped of control characters
- Response validated against schema before returning

**Retry logic**:
```python
# Schema-aware retry
max_retries = 3
for attempt in range(max_retries):
    response = call_claude(prompt)
    try:
        parsed = executiveSummarySchema.parse(json.loads(response))
        return parsed
    except (json.JSONDecodeError, ValidationError) as e:
        if attempt < max_retries - 1:
            # Retry with a schema reminder in prompt
            prompt += "\n\nIMPORTANT: Respond with ONLY valid JSON matching this schema: " + str(executiveSummarySchema)
        else:
            # Last attempt failed; return best-effort response
            return {
                "summary": response,  # Use raw text as summary
                "key_risks": [],
                "recommendations": [],
                "confidence_score": 0.3  # Low confidence due to parse failure
            }
```

---

### 2. Risk Detector

**Purpose**: Analyze workstream data and identify new risks not yet flagged.

**Output schema**:
```typescript
const riskDetectionSchema = z.object({
  risks_detected: z.array(
    z.object({
      type: z.enum(["schedule_delay", "resource_gap", "technical_blocker", "dependency_risk", "other"]),
      severity: z.enum(["critical", "high", "medium", "low"]),
      title: z.string().max(100),
      description: z.string().max(500),
      mitigation_suggestion: z.string().optional()
    })
  ),
  confidence_scores: z.record(z.number().min(0).max(1)).describe("Per-risk confidence")
});
```

**System prompt**:
```
You are a program risk analyst specializing in software delivery.
Analyze workstream status for emerging risks:
- Schedule pressure (% remaining time vs. % remaining work)
- Resource gaps (missing team members, blocked dependencies)
- Technical blockers (design issues, vendor delays, infra gaps)
- Dependency risks (waiting on external teams, unclear handoffs)

Focus on NEW risks not already flagged. Avoid duplicating existing risk descriptions.
Be conservative with "critical" severity; reserve it for program-stopping blockers.
```

**User prompt template**:
```
Analyze this workstream for new risks:

Workstream: {workstream_name}
Phase: {phase}
Progress: {progress}% (target: {target}% at this date)
Days to deadline: {days_remaining}

Recent status updates (last 3):
{latest_status_entries}

Existing flagged risks:
{existing_risk_flags}

Dependencies and blockers mentioned:
{blockers}

Identify ONLY NEW risks not in the existing list. For each, explain why it matters and suggest mitigation.
Return JSON matching the output schema.
```

**Retry logic**:
- Same as Executive Summary (schema-aware retry, max 3 attempts)
- On parse failure, return empty risks array (fail-safe: better to miss a risk than return invalid data)

---

### 3. Milestone Health Predictor

**Purpose**: Predict probability a milestone will be missed based on progress trajectory.

**Output schema**:
```typescript
const milestoneHealthSchema = z.object({
  milestone_id: z.string().uuid(),
  miss_probability: z.number().min(0).max(1),
  reasoning: z.string(),
  confidence: z.number().min(0).max(1)
});
```

**System prompt**:
```
You are a delivery forecasting expert. Predict milestone miss probability based on:
- Historical progress rate (velocity)
- Days remaining vs. work remaining
- Blockers and dependencies
- Team bandwidth signals from status entries

Output a miss_probability: 0.0 (will hit) to 1.0 (will definitely miss).
Be realistic; assume linear progress unless stated otherwise.
```

**User prompt template**:
```
Predict milestone completion risk:

Milestone: {title}
Target date: {target_date}
Days remaining: {days_remaining}
Workstream progress: {current_progress}% / {baseline_expected}%
Velocity (last 7 days): {velocity_percent_per_day}%

Work remaining:
{description_of_remaining_work}

Blockers / dependencies:
{active_blockers}

Confidence factors:
{team_confidence_from_status_entries}

Return JSON with miss_probability (0.0-1.0), reasoning, and confidence score.
```

---

## Prompt Security Checklist

Before deploying any prompt:

- [ ] System prompt is hardcoded (not user-configurable)
- [ ] User data is in separate `messages[].content` (not in system prompt)
- [ ] Output schema is defined and validated
- [ ] Input sanitization removes `<script>`, `{SYSTEM:`, newlines in critical fields
- [ ] Output sanitization strips PII (emails, phone, SSO IDs)
- [ ] Retry logic is schema-aware (not blind retry)
- [ ] Fail-safe fallback exists (return safe default on parse failure)
- [ ] Token limit enforced (max_tokens parameter set)
- [ ] Test cases written for edge cases (empty workstreams, all red status, etc.)
