import { useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useWorkstreamDetail } from "@/hooks/useWorkstreamDetail";
import WorkstreamHeader from "@/components/workstream/WorkstreamHeader";
import WorkstreamTabs from "@/components/workstream/WorkstreamTabs";
import type { TabId } from "@/components/workstream/WorkstreamTabs";
import MilestoneList from "@/components/workstream/MilestoneList";
import RiskList from "@/components/workstream/RiskList";
import StatusTimeline from "@/components/workstream/StatusTimeline";
import AIInsights from "@/components/workstream/AIInsights";
import HealthTrendLine from "@/components/workstream/HealthTrendLine";
import ProgressBar from "@/components/ui/ProgressBar";

// ---- Overview tab content ---------------------------------------------------

interface OverviewProps {
  description: string | null;
  phase: string | null;
  startDate: string | null;
  targetDate: string | null;
  progress: number;
  workstreamName: string;
}

function formatDate(dateStr: string | null): string {
  if (dateStr == null) return "—";
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  });
}

function Overview({
  description,
  phase,
  startDate,
  targetDate,
  progress,
  workstreamName,
}: OverviewProps) {
  return (
    <div className="space-y-6">
      {/* Progress */}
      <div className="bg-navy-light rounded-lg border border-navy-lighter p-5 space-y-3">
        <h3 className="text-sm font-semibold text-slate-300">Overall Progress</h3>
        <div className="space-y-1.5">
          <div className="flex justify-between">
            <span className="text-xs text-slate-500">Completion</span>
            <span className="text-sm font-bold text-slate-200">{progress}%</span>
          </div>
          <ProgressBar
            value={progress}
            label={`${workstreamName} overall progress`}
          />
        </div>
      </div>

      {/* Metadata */}
      <div className="bg-navy-light rounded-lg border border-navy-lighter p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-4">Details</h3>
        <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <dt className="text-xs text-slate-500 mb-0.5">Phase</dt>
            <dd className="text-sm text-slate-200">{phase ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500 mb-0.5">Start Date</dt>
            <dd className="text-sm text-slate-200">{formatDate(startDate)}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate-500 mb-0.5">Target Completion</dt>
            <dd className="text-sm text-slate-200">{formatDate(targetDate)}</dd>
          </div>
        </dl>
      </div>

      {/* Description */}
      {description != null && (
        <div className="bg-navy-light rounded-lg border border-navy-lighter p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">
            Description
          </h3>
          <p className="text-sm text-slate-400 leading-relaxed">{description}</p>
        </div>
      )}

      {/* Health trend line */}
      <HealthTrendLine workstreamName={workstreamName} days={30} />
    </div>
  );
}

// ---- Loading skeleton -------------------------------------------------------

function DetailLoadingSkeleton() {
  return (
    <div
      className="space-y-4 animate-pulse"
      aria-label="Loading workstream detail"
      aria-busy="true"
    >
      {/* Header skeleton */}
      <div className="bg-navy-light rounded-lg border border-navy-lighter p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="h-7 bg-navy-lighter rounded w-64" />
          <div className="flex gap-3">
            <div className="h-6 bg-navy-lighter rounded-full w-16" />
            <div className="h-8 bg-navy-lighter rounded w-28" />
          </div>
        </div>
        <div className="flex gap-4">
          <div className="h-4 bg-navy-lighter rounded w-24" />
          <div className="h-4 bg-navy-lighter rounded w-28" />
          <div className="h-4 bg-navy-lighter rounded w-28" />
        </div>
        <div className="h-2 bg-navy-lighter rounded-full w-full" />
      </div>

      {/* Tabs skeleton */}
      <div className="flex gap-4 border-b border-navy-lighter pb-3">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="h-4 bg-navy-lighter rounded w-20" />
        ))}
      </div>

      {/* Content skeleton */}
      <div className="bg-navy-light rounded-lg border border-navy-lighter p-5 space-y-3">
        <div className="h-4 bg-navy-lighter rounded w-32" />
        <div className="h-2 bg-navy-lighter rounded-full w-full" />
        <div className="grid grid-cols-2 gap-4">
          <div className="h-10 bg-navy-lighter rounded" />
          <div className="h-10 bg-navy-lighter rounded" />
        </div>
      </div>
    </div>
  );
}

// ---- Main page --------------------------------------------------------------

function WorkstreamDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<TabId>("overview");

  const workstreamId = id ?? "";
  const { workstream, statusEntries, milestones, risks, loading, error } =
    useWorkstreamDetail(workstreamId);

  // Derive progress from the most recent status entry.
  const latestEntry = statusEntries[0] ?? null;
  const progress = latestEntry?.progress_percentage ?? 0;

  if (loading) {
    return <DetailLoadingSkeleton />;
  }

  if (error != null) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <div className="w-14 h-14 rounded-full bg-error/20 flex items-center justify-center mb-4">
          <svg
            className="w-7 h-7 text-error"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z"
            />
          </svg>
        </div>
        <h2 className="text-lg font-semibold text-slate-200 mb-2">
          Something went wrong
        </h2>
        <p className="text-sm text-slate-400 max-w-md mb-6">{error}</p>
        <button
          type="button"
          onClick={() => navigate("/workstreams")}
          className="px-4 py-2 bg-swa-blue hover:bg-swa-blue-light text-white text-sm font-medium rounded-md transition-colors"
        >
          Back to Workstreams
        </button>
      </div>
    );
  }

  if (workstream == null) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <h2 className="text-lg font-semibold text-slate-200 mb-2">
          Workstream not found
        </h2>
        <p className="text-sm text-slate-400 max-w-md mb-6">
          This workstream no longer exists or has been deleted.
        </p>
        <button
          type="button"
          onClick={() => navigate("/workstreams")}
          className="px-4 py-2 bg-swa-blue hover:bg-swa-blue-light text-white text-sm font-medium rounded-md transition-colors"
        >
          Back to Workstreams
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Back button */}
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="flex items-center gap-1.5 text-sm text-slate-400 hover:text-slate-200 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue"
        aria-label="Go back"
      >
        <svg
          className="w-4 h-4"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M15.75 19.5L8.25 12l7.5-7.5"
          />
        </svg>
        Back
      </button>

      {/* Header card */}
      <WorkstreamHeader
        workstream={workstream}
        progress={progress}
      />

      {/* Tab navigation */}
      <WorkstreamTabs activeTab={activeTab} onChange={setActiveTab} />

      {/* Tab panels */}
      <div
        role="tabpanel"
        id={`tabpanel-${activeTab}`}
        aria-labelledby={`tab-${activeTab}`}
      >
        {activeTab === "overview" && (
          <Overview
            description={workstream.description}
            phase={workstream.phase}
            startDate={workstream.start_date}
            targetDate={workstream.target_completion_date}
            progress={progress}
            workstreamName={workstream.name}
          />
        )}

        {activeTab === "milestones" && (
          <div className="bg-navy-light rounded-lg border border-navy-lighter overflow-hidden">
            <MilestoneList milestones={milestones} />
          </div>
        )}

        {activeTab === "risks" && (
          <div className="p-0">
            <RiskList risks={risks} />
          </div>
        )}

        {activeTab === "status-history" && (
          <StatusTimeline statusEntries={statusEntries} />
        )}

        {activeTab === "ai-insights" && <AIInsights />}
      </div>
    </div>
  );
}

export default WorkstreamDetailPage;
