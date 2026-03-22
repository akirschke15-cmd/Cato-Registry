import { useWorkstreams } from "@/hooks/useWorkstreams";
import HealthSummary from "@/components/dashboard/HealthSummary";
import DashboardGrid from "@/components/dashboard/DashboardGrid";
import ExecutiveSummary from "@/components/dashboard/ExecutiveSummary";
import RecentActivities from "@/components/dashboard/RecentActivities";
import HealthTrendChart from "@/components/dashboard/HealthTrendChart";
import ExportButton from "@/components/dashboard/ExportButton";
import LoadingState from "@/components/common/LoadingState";
import EmptyState from "@/components/common/EmptyState";
import ErrorState from "@/components/common/ErrorState";

// Demo AI summary shown until the AI pipeline endpoint is wired (Task 005/AI).
// Derived from the dev-fallback workstream states so the summary feels authentic
// during local development and stakeholder demos.
const DEMO_AI_SUMMARY = {
  text: "Across the five Waypoint workstreams, three are tracking on schedule (Change Management, AgentOps, Platform) while two require immediate attention. Agent Design has slipped into at-risk status due to unresolved UX concerns around the agent handoff flow — a follow-up with design leads is needed before end of week. Governance Alignment remains blocked pending the updated AI policy from corporate legal; this has been escalated to Tamara. Overall program health is cautiously positive, with 60% of workstreams green, but the governance blocker poses downstream risk to the Q2 launch timeline if not resolved within the next two weeks.",
  key_risks: [
    "Governance Alignment blocked on corporate AI policy review — no ETA from legal",
    "Agent Design UX handoff concerns could delay integration testing by 2+ weeks",
    "Platform and AgentOps share a dependency on the agent spec that's not yet finalized",
  ],
  recommendations: [
    "Escalate corporate AI policy timeline through VP channel — current blocker affects Q2 launch",
    "Schedule joint design review between Agent Design and AgentOps leads this week",
    "Consider phased rollout: launch Change Management and Platform independently while governance clears",
  ],
};

const DEMO_GENERATED_AT = "March 22, 2026 at 7:00 AM EST";
const DEMO_CONFIDENCE_SCORE = 87;

// Placeholder activities until the status-entry API endpoint is wired (Task 005).
// These are derived from the dev-fallback workstream data so the activity feed
// shows plausible content during local development.
const DEV_PLACEHOLDER_ACTIVITIES = [
  {
    workstream_name: "Change Management",
    workstream_id: "ws-001",
    workstream_health: "green" as const,
    summary: "Stakeholder alignment sessions completed across all three business units. Readiness score up to 78%.",
    created_at: "2026-03-18T14:22:00Z",
    author: "Alex R.",
  },
  {
    workstream_name: "Agent Design",
    workstream_id: "ws-002",
    workstream_health: "yellow" as const,
    summary: "UX review surfaced concerns about agent handoff flow. Scheduling follow-up with design leads.",
    created_at: "2026-03-20T09:05:00Z",
    author: "Isaac M.",
  },
  {
    workstream_name: "Governance Alignment",
    workstream_id: "ws-003",
    workstream_health: "red" as const,
    summary: "Legal review blocked pending updated AI policy from corporate. Escalated to Tamara.",
    created_at: "2026-03-21T16:45:00Z",
    author: "Kevin L.",
  },
  {
    workstream_name: "AgentOps",
    workstream_id: "ws-004",
    workstream_health: "green" as const,
    summary: "Monitoring dashboards deployed to staging. CloudWatch alarms configured for latency and error rate.",
    created_at: "2026-03-19T11:30:00Z",
    author: "Alex R.",
  },
  {
    workstream_name: "Platform",
    workstream_id: "ws-005",
    workstream_health: "green" as const,
    summary: "ECS cluster provisioned. CI/CD pipeline green across all environments.",
    created_at: "2026-03-22T08:00:00Z",
    author: "Isaac M.",
  },
];

function DashboardPage() {
  const { workstreams, loading, error, refetch } = useWorkstreams();

  if (loading) {
    return (
      <main className="p-6 lg:p-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <p className="text-[11px] text-slate-600 uppercase tracking-widest mb-1">Program Overview</p>
            <h1 className="text-2xl font-semibold text-slate-100 tracking-tight">
              Waypoint Visibility Dashboard
            </h1>
          </div>
        </div>
        <LoadingState />
      </main>
    );
  }

  if (error != null) {
    return (
      <main className="p-6 lg:p-8">
        <div className="mb-8">
          <p className="text-[11px] text-slate-600 uppercase tracking-widest mb-1">Program Overview</p>
          <h1 className="text-2xl font-semibold text-slate-100 tracking-tight">
            Waypoint Visibility Dashboard
          </h1>
        </div>
        <ErrorState
          message="Unable to load workstream data. Check your connection and try again."
          onRetry={refetch}
        />
      </main>
    );
  }

  if (workstreams.length === 0) {
    return (
      <main className="p-6 lg:p-8">
        <div className="mb-8">
          <p className="text-[11px] text-slate-600 uppercase tracking-widest mb-1">Program Overview</p>
          <h1 className="text-2xl font-semibold text-slate-100 tracking-tight">
            Waypoint Visibility Dashboard
          </h1>
        </div>
        <EmptyState
          title="No workstreams yet"
          description="No workstreams have been created. An admin can add workstreams from the Settings page."
          icon={
            <svg
              className="w-12 h-12 text-slate-600"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M9 17.25v1.007a3 3 0 01-.879 2.122L7.5 21h9l-.621-.621A3 3 0 0115 18.257V17.25m6-12V15a2.25 2.25 0 01-2.25 2.25H5.25A2.25 2.25 0 013 15V5.25m18 0A2.25 2.25 0 0018.75 3H5.25A2.25 2.25 0 003 5.25m18 0H3"
              />
            </svg>
          }
        />
      </main>
    );
  }

  return (
    <main className="p-6 lg:p-8 space-y-6">
      {/* Page title + export action */}
      <div className="flex items-center justify-between animate-fade-in">
        <div>
          <p className="text-[11px] text-slate-600 uppercase tracking-widest mb-1">Program Overview</p>
          <h1 className="text-2xl font-semibold text-slate-100 tracking-tight">
            Waypoint Visibility Dashboard
          </h1>
        </div>
        <ExportButton />
      </div>

      {/* Row 1: Health summary counts */}
      <HealthSummary workstreams={workstreams} />

      {/* Row 2: Workstream grid */}
      <DashboardGrid workstreams={workstreams} />

      {/* Row 3: AI executive summary + recent activity side by side on wide screens */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <ExecutiveSummary
          summary={DEMO_AI_SUMMARY}
          generatedAt={DEMO_GENERATED_AT}
          confidenceScore={DEMO_CONFIDENCE_SCORE}
        />
        <RecentActivities activities={DEV_PLACEHOLDER_ACTIVITIES} />
      </div>

      {/* Row 4: Health trend lines over time */}
      <HealthTrendChart trends={[]} days={30} />
    </main>
  );
}

export default DashboardPage;
