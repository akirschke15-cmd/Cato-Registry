# Waypoint Visibility Dashboard - AI Pipeline

## Pipeline Overview

Claude API integration for three core operations:

1. **Status Aggregation**: Ingest 5 workstreams → Claude summarizes → Executive summary
2. **Risk Detection**: Analyze workstream data → Claude identifies anomalies → Flag new risks
3. **Milestone Health**: Review milestones + status entries → Claude predicts miss probability

No RAG needed; all context fed directly in prompt (compact enough).

## Status Aggregation Pipeline

**Trigger**: User clicks "Generate Summary" or automatic daily digest (7am EST)

**Stage 1: Ingest**
- Fetch all active workstreams from PostgreSQL
- For each workstream, fetch last 5 status entries, milestones, active risks
- Structure as JSON payload

**Stage 2: Prompt Preparation**
- Build Claude prompt with workstream data
- Include any cross-workstream dependencies (from metadata)
- Include previous week's status trend (if available)

**Stage 3: Claude Call**
```python
response = client.messages.create(
  model="claude-3-5-sonnet-20241022",
  max_tokens=2000,
  messages=[
    {
      "role": "user",
      "content": prompt  # Structured workstream data
    }
  ]
)
```

**Stage 4: Parse Response**
- Extract summary text (free-form narrative)
- Extract JSON structure: `{ key_risks: [...], recommendations: [...], confidence: 0.0-1.0 }`
- Validate response schema

**Stage 5: Cache & Store**
- Cache in Redis (TTL: 1 hour) with key: `summary_{workstream_ids_hash}`
- Store summary in PostgreSQL for audit trail

**Stage 6: Return to Frontend**
- Stream response to frontend (or return cached version)

## Risk Detection Pipeline

**Trigger**: After every new status entry, or on-demand

**Stage 1: Collect Context**
- Fetch workstream: name, phase, target dates, owner
- Fetch last 3 status entries (to detect trends)
- Fetch existing active risks (to avoid duplicates)
- Calculate days until target_completion_date

**Stage 2: Risk Analysis Prompt**
```
Analyze this workstream data and identify potential risks:

Workstream: "Agent Design"
Phase: Phase 1
Progress: 45%
Days to deadline: 12
Recent updates:
  - [Day -2] "On track. Completed API spec review."
  - [Day -1] "Discovered missing dependency on platform team."
  - [Day 0] "Waiting on platform team response; progress blocked."

Existing risks flagged: None

Identify NEW risks based on:
1. Schedule pressure (days remaining vs. progress)
2. Blockers mentioned in status updates
3. Missing dependencies or external waits
4. Tone/sentiment shift in updates

Return JSON: { risks: [{ type, severity, title, description }] }
```

**Stage 3: Claude Analysis**
- Model: Claude 3.5 Sonnet
- Max tokens: 1000
- Temperature: 0 (deterministic)

**Stage 4: Risk Extraction**
- Parse JSON response
- For each detected risk: create RiskFlag with `detected_by: 'ai_detection'`
- Skip if risk already exists (by title fuzzy match)

**Stage 5: Alert (if critical)**
- If severity = 'critical': send Slack notification to workstream owner + Tamara
- Include context: workstream, risk, mitigation suggestion

## Milestone Health Prediction

**Trigger**: Daily at 8am EST (configurable)

**Input**:
- All milestones for all workstreams
- Status entries from last 7 days
- Workstream current progress %

**Prompt**:
```
Predict milestone miss probability for upcoming milestones:

Milestone: "LangGraph integration complete"
Target: 2026-04-15 (15 days away)
Workstream progress: 60%
Recent velocity: ~5% per 3 days (trend: linear)
Blockers: Waiting on platform team (no ETA)

Return JSON: { milestone_id, miss_probability: 0.0-1.0, reasoning }
```

**Stage 4: Store Prediction**
- Update Milestone.metadata.miss_probability
- If probability > 0.7: flag as "At Risk"

## Token Budgets & Cost Estimates

| Operation | Model | Avg Input | Avg Output | Cost/Call | Freq | Monthly Cost |
|-----------|-------|-----------|------------|-----------|------|--------------|
| Status Aggregation (5 streams) | Claude 3.5 Sonnet | 2,000 | 1,500 | ~$0.042 | 1/day | ~$1.26 |
| Risk Detection (per stream) | Claude 3.5 Sonnet | 1,000 | 500 | ~$0.015 | 5/day | ~$2.25 |
| Milestone Prediction (all) | Claude 3.5 Sonnet | 3,000 | 800 | ~$0.044 | 1/day | ~$1.32 |
| **Total (daily)** | - | - | - | ~$0.10 | - | **~$4.83** |

**Pricing basis**: Claude 3.5 Sonnet: $3/1M input tokens, $15/1M output tokens (as of 2026-03)

**Cost optimization**:
- Cache 1-hour summaries to avoid re-running within hour
- Batch risk detection (don't call per stream, call once with all streams)
- Milestone prediction only if target_date < 30 days away

## Error Handling & Retry Logic

**Timeout Handling**:
- If Claude API timeout (> 30s): return cached summary if available
- Log error for monitoring
- Retry max 2 times with exponential backoff (1s, 4s)

**Schema Validation Failure**:
- If parsed JSON doesn't match expected schema: log error, fallback to raw text
- Don't fail the API call; partial response is better than error

**Rate Limiting**:
- Claude API: 50 requests/min (Anthropic default)
- Batch aggregation calls (don't hammer API)
- Queue risk detection jobs with SQS/Celery if volume high

**Fallback Strategy**:
- If all Claude calls fail: return "Unable to generate AI summary" gracefully
- Never return error to user; always provide fallback UI

## Prompt Injection Defense

**Input Sanitization**:
- Workstream names, status summaries: strip any `<script>` or `{SYSTEM:` prefixes
- Use Pydantic models to validate structure before passing to Claude

**Prompt Template Lockdown**:
- System prompt is hardcoded in code (not user-configurable)
- All user-controlled data passed in separate `messages[].content` (no injection points)
- Example:
  ```python
  # SAFE: User data in message content, not system prompt
  response = client.messages.create(
    system="You are a Waypoint status analyzer.",  # Hardcoded
    messages=[
      {"role": "user", "content": f"Analyze: {user_data}"}  # Sanitized
    ]
  )
  ```

**Output Sanitization**:
- Strip any PII from generated summaries before returning to frontend
- HTML-escape all rendered text to prevent XSS
- Remove email addresses, phone numbers, SSO IDs from generated content
