# Waypoint Visibility Dashboard - Edge Cases

## Empty States

| View | Condition | What to Show |
|------|-----------|-------------|
| Dashboard | No workstreams created | Large card: "No workstreams yet. Admin, create one to get started." with button → Settings |
| Workstream Detail / Milestones | No milestones | "No milestones for this workstream yet." + "New Milestone" button |
| Workstream Detail / Risks | No risks | "No active risks. Great! 💚" |
| Workstream Detail / Status History | No status entries | "No status updates yet. Post your first update." + "New Status" button |
| Dashboard / Executive Summary | Claude API error | "Unable to generate AI summary. Try again or contact support." |
| Users (Admin) | No users assigned to workstream | "No users assigned. Add leads and viewers." |

## Error States

| HTTP Status | Cause | User Message | Recovery Action |
|-------------|-------|-------------|-----------------|
| 400 | Invalid request (e.g., progress_percentage > 100) | "Invalid input: progress must be 0-100" | Highlight invalid field, focus input |
| 401 | JWT expired or missing | "Your session expired. Please log in again." | Redirect to SSO login page |
| 403 | User lacks permission (e.g., viewer tries to edit) | "You don't have permission to update this workstream." | Show read-only view instead |
| 404 | Workstream doesn't exist | "This workstream no longer exists or has been deleted." | Redirect to dashboard |
| 429 | Rate limit exceeded (>100 req/min) | "Too many requests. Please wait a moment and try again." | Disable button for 60s, show countdown timer |
| 500 | Server error (DB down, Claude API down) | "Something went wrong. Our team is looking into it. Try again in a moment." | Show retry button, log error ID to support team |
| 503 | Service unavailable (deployment in progress) | "Service temporarily unavailable. Expected to be back in ~5 minutes." | Auto-retry every 5s, show spinner |

## Loading States

### Dashboard Grid
```
┌─────────────────────────────────────┐
│ ▮▮▮▮▮ ▮▮▮▮ ▮▮▮                      │  (Health summary: 3 skeleton boxes)
├─────────────────────────────────────┤
│ ╭─────────────────╮  ╭─────────────╮│  (Workstream cards: 2 per row)
│ │ ▮▮▮▮▮▮ ▮▮▮▮  ▯│  │ ▮▮▮▮▮▮ ▮▮▮▮ ▯││
│ │ ▮▮▮▮ (50%)  ▯▯ │  │ ▮▮▮▮ (75%) ▯▯││
│ │ ▮▮▮▮▮ ▮▮▮▮▮   │  │ ▮▮▮▮▮ ▮▮▮  │
│ ╰─────────────────╯  ╰─────────────╯│
└─────────────────────────────────────┘
```
Skeleton cards show:
- Workstream name (gray shimmer bar)
- Progress bar (gray shimmer)
- Status badges (gray shimmer boxes)

### Workstream Detail Page
```
┌─────────────────────────────────────┐
│ ← ▮▮▮▮ ▮▮▮ ▮▮  (Back, Title, Health) │
├─────────────────────────────────────┤
│ Tabs: Overview | Milestones | Risks │
├─────────────────────────────────────┤
│ ▮▮▮▮▮ (progress bar skeleton)       │
│ ▮▮▮▮▮▮ ▮▮▮▮ ▮▮▮▮ ▮▮▮▮           │
│ ▮▮▮▮▮ ▮▮▮▮ ▮▮▮▮ ▮▮▮▮           │
└─────────────────────────────────────┘
```

### Status Entry Form
```
When user clicks "New Status":
1. Spinner overlay on card (don't disable UI)
2. "Submitting..." text on button
3. Button disabled
4. If takes > 3s, show inline spinner + "Still saving..."
5. On success: toast "Status updated!" + fade out
6. On error: show error message, re-enable button
```

## Specific Edge Cases

### Auth & Sessions
- [ ] JWT expires mid-session → show "Session expired" modal, redirect to login
- [ ] User logged in, SSO credential revoked by admin → next API call returns 401, auto-logout
- [ ] User is in 2 roles (admin + lead) → highest privilege applied (admin)
- [ ] SAML response missing email attribute → create user with email as ""
- [ ] User hasn't logged in for 90 days → account still accessible (no deactivation)

### Workstreams
- [ ] Create workstream with target_date in the past → allow, but flag as "overdue from start"
- [ ] Delete workstream that has active milestones → prevent with warning
- [ ] Archive workstream (status=complete) but user updates it again → allow state transition back to active
- [ ] Workstream with all milestones complete but progress < 100% → allow (not auto-complete)
- [ ] Workstream with 0% progress for 30+ days → risk detector flags as stalled

### Milestones
- [ ] Create milestone with target_date before workstream start_date → 400 error
- [ ] Create milestone with target_date in the past → allow, show "Overdue"
- [ ] Mark milestone complete, then add new status entry with blockers → keep milestone complete (don't revert)
- [ ] Milestone depends on another that's marked missed → warn "Dependency missed, this is at risk"
- [ ] Delete milestone with dependencies → prevent, show which milestones depend on it

### Status Entries
- [ ] Submit status with progress=0% (even if previously 50%) → allow (regression is valid)
- [ ] Submit status with 50 blockers (massive list) → truncate at 20 for UI, keep all in DB
- [ ] Submit same summary text twice in a row → allow (duplicate updates are valid)
- [ ] Edit previously submitted status → not allowed (immutable audit trail)

### Risk Flags
- [ ] Create duplicate risk (same title, same workstream) → warn "Risk with similar title exists" but allow
- [ ] Mark risk resolved, then immediately create identical risk → allow (old one is resolved, new one is active)
- [ ] AI detector creates critical risk, user immediately marks as false positive → allow, keep resolved_at
- [ ] Risk with severity='critical' but is_active=false → still shows in resolved list (audit)
- [ ] User manually detects same risk as AI detector (same title) → manually created one is "primary", AI-detected one auto-resolved as duplicate

### AI Integration
- [ ] Claude API returns summary with email addresses → PII stripped before display
- [ ] Claude API timeout after 25s → return cached summary if < 1 hour old
- [ ] Claude API rate limit (50 req/min) exceeded → queue request, retry after delay
- [ ] Claude API returns non-JSON response → log error, return fallback summary
- [ ] Claude API costs > $0.20/call (token budget exceeded) → log alert, continue serving (don't hard-fail)
- [ ] Workstream data too large for Claude context window (>100k tokens) → truncate recent entries, note truncation in prompt

### Multi-user Scenarios
- [ ] User A creates risk, User B marks it resolved → both see updated state immediately (no stale cache)
- [ ] User A and User B edit same workstream simultaneously → last write wins (no conflict resolution)
- [ ] User A is workstream lead, removed from role by admin mid-session → next API call returns 403 on edit
- [ ] Workstream owned by User A, User A is deactivated by admin → workstream becomes unowned (alert other admins)

### Data & Consistency
- [ ] Bulk status update (5 streams at once, 2 fail) → show partial success toast
- [ ] Database connection drops mid-request → return 500 with "Service temporarily unavailable"
- [ ] Milestone's dependency chain broken (dependency deleted) → query succeeds, show "Dependency deleted"
- [ ] RiskFlag references deleted workstream (orphaned) → query filters out orphaned risks gracefully
- [ ] Workstream has 10,000 status entries → paginate query, load on-demand (not all at once)

### Network & Performance
- [ ] User on slow network (3G, 2Mbps) → lazy-load large workstream cards, show skeleton while fetching
- [ ] Upload large CSV of milestones (500 rows) → queue batch import, show progress bar
- [ ] Dashboard with 50 workstreams → virtualize list, render only visible items
- [ ] API response for dashboard takes 5s → show loading state, don't timeout
- [ ] CloudFront cache miss → frontend fetches from origin, ~200ms latency (acceptable)

### Timezone Handling
- [ ] User in PT, workstream target_date is 2026-04-15 (ambiguous timezone) → store as UTC, display in user's TZ
- [ ] Daylight saving time transition → milestones and tasks don't shift times (stored as UTC)
- [ ] "Days remaining" calculation → use server timezone (UTC) for consistency

### Special Characters & Internationalization
- [ ] Workstream name with emoji (✅, 🚀) → render correctly, no encoding issues
- [ ] Status update with Chinese characters → store/retrieve correctly, no truncation
- [ ] Risk title with special chars (&, <, >, quotes) → HTML-escape on display
- [ ] Very long workstream name (>200 chars) → truncate in card view, show full in detail page
