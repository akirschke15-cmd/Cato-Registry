import { useNavigate } from "react-router-dom";
import type { Workstream, HealthColor, WorkstreamStatus } from "@/types/workstream";
import { cn, GLASS_CARD } from "@/lib/utils";
import { HEALTH_LABEL } from "@/lib/colors";
import HealthDot from "@/components/ui/HealthDot";

interface DashboardGridProps {
  workstreams: Workstream[];
}

// ---- helpers ----------------------------------------------------------------

// Card-specific status badge uses inline className strings (not the Badge component).
const STATUS_BADGE: Record<WorkstreamStatus, { label: string; className: string }> = {
  active: { label: "Active", className: "bg-swa-blue/10 text-swa-blue-light border border-swa-blue/20" },
  at_risk: { label: "At Risk", className: "bg-warning/10 text-warning border border-warning/20" },
  blocked: { label: "Blocked", className: "bg-error/10 text-error border border-error/20" },
  complete: { label: "Complete", className: "bg-success/10 text-success border border-success/20" },
};

// Progress fill glow per health color
const HEALTH_PROGRESS_GLOW: Record<HealthColor, string> = {
  green: "shadow-[0_0_6px_rgba(34,197,94,0.5)]",
  yellow: "shadow-[0_0_6px_rgba(255,191,0,0.5)]",
  red: "shadow-[0_0_6px_rgba(200,16,46,0.5)]",
};

// Progress percentage derived from health as a visual placeholder — hoisted to
// module scope because it is a pure constant that never changes between renders.
const progressPlaceholder: Record<HealthColor, number> = {
  green: 75,
  yellow: 45,
  red: 20,
};

// ---- WorkstreamCard (sub-component) -----------------------------------------

interface WorkstreamCardProps {
  workstream: Workstream;
  animationDelay?: string;
}

function WorkstreamCard({ workstream, animationDelay = "" }: WorkstreamCardProps) {
  const navigate = useNavigate();
  const { label: statusLabel, className: statusClass } =
    STATUS_BADGE[workstream.status];

  const healthLabel = HEALTH_LABEL[workstream.current_health];
  const progressGlow = HEALTH_PROGRESS_GLOW[workstream.current_health];
  const progress = progressPlaceholder[workstream.current_health];

  function handleClick() {
    navigate(`/workstreams/${workstream.id}`);
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLElement>) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      navigate(`/workstreams/${workstream.id}`);
    }
  }

  return (
    <article
      tabIndex={0}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      className={cn(
        // Glassmorphism card
        GLASS_CARD, "p-5",
        "flex flex-col gap-3 cursor-pointer outline-none",
        // Hover: lift + border brighten + glow
        "transition-all duration-300",
        "hover:border-white/[0.12] hover:-translate-y-0.5 hover:shadow-glow-sm hover:shadow-card-hover",
        // Focus visible ring
        "focus-visible:ring-2 focus-visible:ring-swa-blue/50 focus-visible:ring-offset-2 focus-visible:ring-offset-transparent",
        // Staggered entrance
        "animate-fade-in",
        animationDelay,
      )}
      aria-label={`${workstream.name} workstream card`}
    >
      {/* Header row */}
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-100 leading-snug line-clamp-2 tracking-tight">
          {workstream.name}
        </h3>
        <span
          className={cn(
            "flex-shrink-0 text-[11px] font-medium px-2 py-0.5 rounded-full uppercase tracking-wider",
            statusClass
          )}
        >
          {statusLabel}
        </span>
      </div>

      {/* Health indicator row */}
      <div className="flex items-center gap-2">
        <span aria-label={`Health: ${healthLabel}`}>
          <HealthDot health={workstream.current_health} />
        </span>
        <span className="text-xs text-slate-500">{healthLabel}</span>
        {workstream.phase != null && (
          <>
            <span className="text-slate-700 text-xs">·</span>
            <span className="text-xs text-slate-500">{workstream.phase}</span>
          </>
        )}
      </div>

      {/* Progress bar — thin, glowing */}
      <div>
        <div className="flex justify-between mb-1.5">
          <span className="text-[11px] text-slate-600 uppercase tracking-wider">Progress</span>
          <span className="text-[11px] text-slate-500 font-mono">{progress}%</span>
        </div>
        <div
          className="h-1 w-full bg-white/[0.06] rounded-full overflow-hidden"
          role="progressbar"
          aria-valuenow={progress}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label={`${workstream.name} progress`}
        >
          <div
            className={cn(
              "h-full rounded-full transition-all duration-700 ease-out",
              progressGlow,
              {
                "bg-success": workstream.current_health === "green",
                "bg-warning": workstream.current_health === "yellow",
                "bg-error": workstream.current_health === "red",
              }
            )}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* Owner placeholder */}
      <div className="flex items-center gap-2 mt-auto">
        <div className="w-5 h-5 rounded-full bg-white/[0.05] border border-white/[0.08] flex items-center justify-center">
          <svg
            className="w-3 h-3 text-slate-600"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
            />
          </svg>
        </div>
        <span className="text-[11px] text-slate-600">
          {workstream.owner_id != null ? "Lead assigned" : "No lead"}
        </span>
      </div>
    </article>
  );
}

// ---- DashboardGrid ----------------------------------------------------------

function DashboardGrid({ workstreams }: DashboardGridProps) {
  const delays = ["delay-100", "delay-150", "delay-200", "delay-300", "delay-400", "delay-500"];

  return (
    <section aria-label="Workstream grid">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {workstreams.map((workstream, idx) => (
          <WorkstreamCard
            key={workstream.id}
            workstream={workstream}
            animationDelay={delays[idx % delays.length]}
          />
        ))}
      </div>
    </section>
  );
}

export default DashboardGrid;
