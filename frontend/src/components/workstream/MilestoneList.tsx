import type { Milestone, MilestoneStatus, Priority } from "@/types/workstream";
import { cn, formatDate } from "@/lib/utils";
import Badge from "@/components/ui/Badge";
import type { BadgeVariant } from "@/components/ui/Badge";

interface MilestoneListProps {
  milestones: Milestone[];
}

// ---- helpers ----------------------------------------------------------------

const MILESTONE_STATUS_BADGE: Record<
  MilestoneStatus,
  { label: string; variant: BadgeVariant }
> = {
  planned: { label: "Planned", variant: "default" },
  in_progress: { label: "In Progress", variant: "info" },
  complete: { label: "Complete", variant: "success" },
  missed: { label: "Missed", variant: "error" },
};

const PRIORITY_BADGE: Record<Priority, { label: string; variant: BadgeVariant }> = {
  critical: { label: "Critical", variant: "error" },
  high: { label: "High", variant: "warning" },
  medium: { label: "Medium", variant: "info" },
  low: { label: "Low", variant: "default" },
};

function isOverdue(milestone: Milestone): boolean {
  if (milestone.status === "complete") return false;
  if (milestone.target_date == null) return false;
  return new Date(milestone.target_date) < new Date();
}

// ---- MilestoneRow (sub-component) -------------------------------------------

function MilestoneRow({ milestone }: { milestone: Milestone }) {
  const overdue = isOverdue(milestone);
  const { label: statusLabel, variant: statusVariant } =
    MILESTONE_STATUS_BADGE[milestone.status];
  const { label: priorityLabel, variant: priorityVariant } =
    PRIORITY_BADGE[milestone.priority];

  return (
    <tr
      className={cn(
        "border-b border-navy-lighter transition-colors",
        overdue ? "bg-error/5" : "hover:bg-navy-lighter/30"
      )}
    >
      {/* Title */}
      <td className="py-3 pl-4 pr-6">
        <div className="flex flex-col gap-0.5">
          <span
            className={cn(
              "text-sm font-medium",
              overdue ? "text-error" : "text-slate-200"
            )}
          >
            {milestone.title}
          </span>
          {milestone.description != null && (
            <span className="text-xs text-slate-500 line-clamp-1">
              {milestone.description}
            </span>
          )}
          {overdue && (
            <span className="text-xs text-error font-medium">Overdue</span>
          )}
        </div>
      </td>

      {/* Status */}
      <td className="py-3 px-3">
        <Badge variant={statusVariant}>{statusLabel}</Badge>
      </td>

      {/* Priority */}
      <td className="py-3 px-3">
        <Badge variant={priorityVariant}>{priorityLabel}</Badge>
      </td>

      {/* Target date */}
      <td className="py-3 pl-3 pr-4 text-sm text-slate-400 whitespace-nowrap">
        {formatDate(milestone.target_date)}
      </td>
    </tr>
  );
}

// ---- MilestoneList ----------------------------------------------------------

function MilestoneList({ milestones }: MilestoneListProps) {
  if (milestones.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="w-12 h-12 rounded-full bg-navy-lighter flex items-center justify-center mb-4">
          <svg
            className="w-6 h-6 text-slate-500"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <p className="text-sm font-medium text-slate-300 mb-1">No milestones yet</p>
        <p className="text-xs text-slate-500">
          No milestones for this workstream yet.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left" aria-label="Milestones">
        <thead>
          <tr className="border-b border-navy-lighter">
            <th className="py-3 pl-4 pr-6 text-xs font-semibold text-slate-500 uppercase tracking-wide">
              Milestone
            </th>
            <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">
              Status
            </th>
            <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">
              Priority
            </th>
            <th className="py-3 pl-3 pr-4 text-xs font-semibold text-slate-500 uppercase tracking-wide whitespace-nowrap">
              Target Date
            </th>
          </tr>
        </thead>
        <tbody>
          {milestones.map((milestone) => (
            <MilestoneRow key={milestone.id} milestone={milestone} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default MilestoneList;
