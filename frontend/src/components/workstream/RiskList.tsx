import { useState } from "react";
import type { RiskFlag, Severity, RiskType } from "@/types/workstream";
import { cn } from "@/lib/utils";
import Badge from "@/components/ui/Badge";
import type { BadgeVariant } from "@/components/ui/Badge";

interface RiskListProps {
  risks: RiskFlag[];
}

// ---- helpers ----------------------------------------------------------------

const SEVERITY_BADGE: Record<Severity, { label: string; variant: BadgeVariant }> = {
  critical: { label: "Critical", variant: "error" },
  high: { label: "High", variant: "warning" },
  medium: { label: "Medium", variant: "warning" },
  low: { label: "Low", variant: "success" },
};

const RISK_TYPE_LABEL: Record<RiskType, string> = {
  schedule_delay: "Schedule Delay",
  resource_gap: "Resource Gap",
  technical_blocker: "Technical Blocker",
  dependency_risk: "Dependency Risk",
  other: "Other",
};

const SEVERITY_BORDER: Record<Severity, string> = {
  critical: "border-l-error",
  high: "border-l-warning",
  medium: "border-l-yellow-500",
  low: "border-l-success",
};

// ---- RiskCard (sub-component) -----------------------------------------------

function RiskCard({ risk }: { risk: RiskFlag }) {
  const { label: severityLabel, variant: severityVariant } =
    SEVERITY_BADGE[risk.severity];
  const typeLabel = RISK_TYPE_LABEL[risk.risk_type];

  return (
    <article
      className={cn(
        "bg-navy-light rounded-lg border border-navy-lighter border-l-4 p-4 space-y-2",
        SEVERITY_BORDER[risk.severity],
        !risk.is_active && "opacity-60"
      )}
      aria-label={`Risk: ${risk.title}`}
    >
      {/* Header row */}
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <h4 className="text-sm font-semibold text-slate-100 leading-snug">
            {risk.title}
          </h4>
          {risk.detected_by === "ai_detection" && (
            <span className="text-xs text-swa-blue-light bg-swa-blue/20 px-1.5 py-0.5 rounded font-medium whitespace-nowrap">
              AI Detected
            </span>
          )}
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          <Badge variant={severityVariant}>{severityLabel}</Badge>
          <Badge variant="default">{typeLabel}</Badge>
        </div>
      </div>

      {/* Description */}
      {risk.description != null && (
        <p className="text-sm text-slate-400 leading-relaxed">{risk.description}</p>
      )}

      {/* Mitigation plan */}
      {risk.mitigation_plan != null && (
        <div className="pt-1">
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
            Mitigation:
          </span>{" "}
          <span className="text-sm text-slate-300">{risk.mitigation_plan}</span>
        </div>
      )}

      {/* Resolved at (only shown if inactive) */}
      {!risk.is_active && risk.resolved_at != null && (
        <p className="text-xs text-slate-500">
          Resolved{" "}
          {new Date(risk.resolved_at).toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            year: "numeric",
          })}
        </p>
      )}
    </article>
  );
}

// ---- RiskList ---------------------------------------------------------------

function RiskList({ risks }: RiskListProps) {
  const [showResolved, setShowResolved] = useState(false);

  const activeRisks = risks.filter((r) => r.is_active);
  const resolvedRisks = risks.filter((r) => !r.is_active);
  const visibleRisks = showResolved ? risks : activeRisks;

  if (activeRisks.length === 0 && resolvedRisks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-12 h-12 rounded-full bg-success/20 flex items-center justify-center mb-4">
          <svg
            className="w-6 h-6 text-success"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <p className="text-sm font-medium text-slate-300 mb-1">No active risks</p>
        <p className="text-xs text-slate-500">
          No active risks identified. Great work!
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Controls */}
      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">
          {activeRisks.length} active{" "}
          {activeRisks.length === 1 ? "risk" : "risks"}
          {resolvedRisks.length > 0 &&
            `, ${resolvedRisks.length} resolved`}
        </p>
        {resolvedRisks.length > 0 && (
          <button
            type="button"
            onClick={() => setShowResolved((prev) => !prev)}
            className="text-xs text-swa-blue-light hover:text-slate-200 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue"
          >
            {showResolved ? "Hide resolved" : "Show resolved"}
          </button>
        )}
      </div>

      {/* Risk cards */}
      <div className="space-y-3" aria-label="Risk list">
        {visibleRisks.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <div className="w-10 h-10 rounded-full bg-success/20 flex items-center justify-center mb-3">
              <svg
                className="w-5 h-5 text-success"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <p className="text-sm text-slate-300">No active risks</p>
            <p className="text-xs text-slate-500 mt-1">
              All identified risks have been resolved.
            </p>
          </div>
        ) : (
          visibleRisks.map((risk) => <RiskCard key={risk.id} risk={risk} />)
        )}
      </div>
    </div>
  );
}

export default RiskList;
