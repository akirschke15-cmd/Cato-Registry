# Waypoint Visibility Dashboard - Component Tree

## Design Tokens

```css
/* Colors - Dark dashboard theme with SWA brand */
--color-bg-primary: #0A0F1C;      /* Deep navy background */
--color-bg-secondary: #141B2D;    /* Slightly lighter blue-gray */
--color-accent: #304CB2;           /* SWA Blue */
--color-text-primary: #F0F0F0;     /* Off-white for readability */
--color-text-secondary: #8892A4;   /* Muted gray-blue for secondary text */
--color-success: #22C55E;           /* Green for healthy status */
--color-warning: #FFBF00;           /* SWA Gold for warnings */
--color-error: #C8102E;             /* SWA Red for critical issues */

/* Typography */
--font-sans: 'Inter', 'Segoe UI', system-ui, sans-serif;
--font-mono: 'JetBrains Mono', 'Fira Code', monospace;
--font-weight-regular: 400;
--font-weight-medium: 500;
--font-weight-semibold: 600;
--font-weight-bold: 700;

--font-size-xs: 0.75rem;     /* 12px */
--font-size-sm: 0.875rem;    /* 14px */
--font-size-base: 1rem;      /* 16px */
--font-size-lg: 1.125rem;    /* 18px */
--font-size-xl: 1.25rem;     /* 20px */
--font-size-2xl: 1.5rem;     /* 24px */

/* Spacing - 4px base unit */
--space-1: 0.25rem;   /* 4px */
--space-2: 0.5rem;    /* 8px */
--space-3: 0.75rem;   /* 12px */
--space-4: 1rem;      /* 16px */
--space-6: 1.5rem;    /* 24px */
--space-8: 2rem;      /* 32px */
--space-12: 3rem;     /* 48px */

/* Border Radius */
--radius-none: 0;
--radius-sm: 0.25rem;   /* 4px */
--radius-md: 0.5rem;    /* 8px */
--radius-lg: 0.75rem;   /* 12px */
--radius-xl: 1rem;      /* 16px */

/* Shadows */
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.1);
--shadow-md: 0 4px 6px rgba(0, 0, 0, 0.15);
--shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.2);

/* Breakpoints (mobile-first) */
--breakpoint-sm: 640px;
--breakpoint-md: 1024px;
--breakpoint-lg: 1280px;
--breakpoint-xl: 1536px;

/* Z-index scale */
--z-base: 0;
--z-dropdown: 100;
--z-sticky: 200;
--z-modal: 300;
--z-toast: 400;
```

## Component Hierarchy

```
App
├── AuthProvider (Outlet for SSO redirect)
├── MainLayout (Protected)
│   ├── Sidebar
│   │   ├── Logo (SWA + "Waypoint")
│   │   ├── Navigation
│   │   │   ├── DashboardLink
│   │   │   ├── WorkstreamsLink
│   │   │   ├── RisksLink
│   │   │   └── SettingsLink (admin only)
│   │   ├── UserMenu
│   │   │   ├── UserAvatar
│   │   │   ├── UserName + Role
│   │   │   └── LogoutButton
│   │   └── StatusIndicator (connection health)
│   ├── TopHeader
│   │   ├── Breadcrumbs
│   │   ├── PageTitle
│   │   ├── RefreshButton
│   │   └── UserMenuDropdown
│   └── MainContent
│       ├── DashboardPage
│       │   ├── HealthSummaryCards (green/yellow/red counts)
│       │   ├── DashboardGrid
│       │   │   ├── WorkstreamCard (for each workstream)
│       │   │   │   ├── WorkstreamHeader
│       │   │   │   │   ├── WorkstreamName
│       │   │   │   │   ├── HealthIndicator
│       │   │   │   │   └── OwnerAvatar
│       │   │   │   ├── ProgressBar (0-100%)
│       │   │   │   ├── StatusBadge (active/at_risk/blocked)
│       │   │   │   ├── MilestoneCompact (upcoming 2 milestones)
│       │   │   │   ├── RiskSummary (critical count)
│       │   │   │   ├── LastUpdateTime
│       │   │   │   └── DetailButton (→ WorkstreamDetail)
│       │   │   └── EmptyState (if no workstreams)
│       │   ├── ExecutiveSummary (Claude-generated)
│       │   │   ├── SummaryText (rich text)
│       │   │   ├── KeyRisks (collapsible list)
│       │   │   └── Recommendations (bullet list)
│       │   └── RecentActivities (feed of latest status entries)
│       ├── WorkstreamDetailPage
│       │   ├── WorkstreamHeader
│       │   │   ├── BackButton
│       │   │   ├── WorkstreamTitle
│       │   │   ├── HealthIndicator
│       │   │   ├── Status selector (active/at_risk/blocked/complete)
│       │   │   └── OwnerInfo
│       │   ├── TabBar
│       │   │   ├── OverviewTab
│       │   │   ├── MilestonesTab
│       │   │   ├── RisksTab
│       │   │   ├── StatusHistoryTab
│       │   │   └── AIInsightsTab
│       │   ├── TabContent
│       │   │   ├── Overview
│       │   │   │   ├── ProgressBar
│       │   │   │   ├── MetadataDisplay
│       │   │   │   ├── DatesDisplay
│       │   │   │   └── DescriptionText
│       │   │   ├── Milestones
│       │   │   │   ├── MilestoneList
│       │   │   │   │   └── MilestoneItem (for each)
│       │   │   │   │       ├── Title
│       │   │   │   │       ├── TargetDate
│       │   │   │   │       ├── StatusBadge
│       │   │   │   │       └── EditButton
│       │   │   │   └── AddMilestoneButton
│       │   │   ├── Risks
│       │   │   │   ├── RiskList
│       │   │   │   │   └── RiskCard (for each)
│       │   │   │   │       ├── RiskTitle
│       │   │   │   │       ├── SeverityBadge (critical/high/medium/low)
│       │   │   │   │       ├── RiskType
│       │   │   │   │       ├── MitigationPlan
│       │   │   │   │       ├── AiDetectedBadge (if auto-detected)
│       │   │   │   │       └── ResolveButton
│       │   │   │   └── AddRiskButton
│       │   │   ├── StatusHistory
│       │   │   │   ├── TimelineView
│       │   │   │   │   └── StatusEntryCard (for each)
│       │   │   │   │       ├── Date
│       │   │   │   │       ├── Summary
│       │   │   │   │       ├── ProgressPercentage
│       │   │   │   │       ├── Blockers (if any)
│       │   │   │   │       └── NextSteps (if any)
│       │   │   │   ├── AddStatusButton
│       │   │   │   └── ExportButton (CSV)
│       │   │   └── AIInsights
│       │   │       ├── InsightsSummary (Claude-generated)
│       │   │       ├── AnomalyAlert (if detected)
│       │   │       └── RefreshButton
│       │   └── RightSidebar (optional, collapsible)
│       │       ├── DependenciesList (if any)
│       │       ├── RelatedWorkstreams
│       │       └── NotesPanel
│       └── SettingsPage (admin only)
│           ├── WorkstreamManagement
│           │   ├── AddWorkstreamForm
│           │   └── WorkstreamList
│           ├── UserManagement
│           │   ├── UserRoleAssignment
│           │   └── WorkstreamOwnerAssignment
│           └── SystemSettings
│               └── AICostDashboard (token usage, API costs)
└── GlobalModals/Toasts
    ├── ConfirmDialog
    ├── ErrorToast
    ├── SuccessToast
    └── LoadingOverlay
```

## Design System Components

### Primitives (src/components/ui/)

| Component | States | Variant |
|-----------|--------|---------|
| Button | idle, hover, active, disabled | primary, secondary, danger, ghost |
| Input | idle, focus, error, disabled | text, email, number, password |
| Select | idle, open, error, disabled | single, multi |
| Card | hover (optional lift) | - |
| Badge | - | success, warning, error, info |
| ProgressBar | - | smooth animation |
| Checkbox | checked, indeterminate, disabled | - |
| RadioButton | selected, disabled | - |
| Modal | open, closing | fullscreen, centered |
| Dropdown | open, closed | - |
| Tooltip | visible, hidden | - |
| Avatar | - | initials, image |
| Spinner | rotating | - |
| Tabs | active, inactive | underline, pill |

### Feature Components (src/components/)

| Component | Purpose | Data Source |
|-----------|---------|-------------|
| WorkstreamCard | Summary view of workstream | API: /workstreams |
| RiskBadge | Risk severity indicator | Workstream.current_risk |
| HealthIndicator | Green/yellow/red status | Workstream.current_health |
| MilestoneList | Upcoming/overdue milestones | API: /milestones |
| StatusTimeline | Historical status entries | API: /status-entries |
| ExecutiveSummary | Claude-generated text | API: /summarize |
| DependencyGraph | Workstream relationships | Workstream.metadata |

## Page Routes

| Route | Component | Auth Required | Role Required |
|-------|-----------|---------------|---------------|
| `/login` | LoginPage (redirects to SWA SSO) | No | - |
| `/auth/saml-callback` | (SAML handler, redirects to dashboard) | SAML assertion | - |
| `/dashboard` | DashboardPage | Yes | Any |
| `/workstreams` | WorkstreamListPage | Yes | Any |
| `/workstreams/:id` | WorkstreamDetailPage | Yes | Any (read), Lead (write) |
| `/workstreams/:id/milestones` | MilestoneSubpage | Yes | Lead (write) |
| `/workstreams/:id/risks` | RisksSubpage | Yes | Lead (write) |
| `/settings` | SettingsPage | Yes | Admin only |
| `/logout` | (Clears JWT, redirects to /login) | Yes | - |

## Client vs Server Rendering

| Component | Rendering | Reason |
|-----------|-----------|--------|
| MainLayout, Sidebar | Client (React) | Interactive navigation, stateful |
| DashboardPage grid | Client (React) | Real-time updates, polling, animations |
| WorkstreamCard | Client (React) | Hover effects, micro-interactions |
| ExecutiveSummary | Client (React) | Can be streamed from Claude API, optional animation |
| Static content (copy, icons) | Static assets (S3) | CDN-cached, immutable |
| PDF exports | Server-side (FastAPI) | Better control over formatting |

## Responsive Breakpoints

- **Mobile (< 640px)**: Single-column layout, full-width cards, stacked sidebar
- **Tablet (640px - 1024px)**: 2-column grid, sidebar collapses to icons
- **Desktop (> 1024px)**: 3-4 column grid, full sidebar always visible
- **XL (> 1280px)**: Same as desktop (no further expansion)
