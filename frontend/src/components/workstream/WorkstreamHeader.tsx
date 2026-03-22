import type { Workstream } from "@/types/workstream";
import { cn, formatDate } from "@/lib/utils";
import { HEALTH_DOT_CLASS, HEALTH_LABEL, STATUS_VARIANT, STATUS_LABEL } from "@/lib/colors";
import Badge from "@/components/ui/Badge";
import ProgressBar from "@/components/ui/ProgressBar";
import type { BadgeVariant } from "@/components/ui/Badge";

interface WorkstreamHeaderProps {
  workstream: Workstream;
  progress: number;
  onUpdateStatus?: () => void;
}

// ---- component --------------------------------------------------------------

function WorkstreamHeader({
  workstream,
  progress,
  onUpdateStatus,
}: WorkstreamHeaderProps) {
  const statusLabel = STATUS_LABEL[workstream.status];
  const statusVariant = STATUS_VARIANT[workstream.status] as BadgeVariant;

  const dotClass = HEALTH_DOT_CLASS[workstream.current_health];
  const healthLabel = HEALTH_LABEL[workstream.current_health];

  return (
    <header className="bg-navy-light rounded-lg border border-navy-lighter p-6 space-y-4">
      {/* Top row: name + status badge + update button */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          {/* Health indicator dot */}
          <span
            className={cn("w-3 h-3 rounded-full flex-shrink-0 mt-1", dotClass)}
            aria-label={`Health: ${healthLabel}`}
          />
          <h1 className="text-2xl font-bold text-slate-100 leading-tight">
            {workstream.name}
          </h1>
        </div>

        <div className="flex items-center gap-3 flex-shrink-0">
          <Badge variant={statusVariant} size="md">
            {statusLabel}
          </Badge>
          <button
            type="button"
            onClick={onUpdateStatus}
            className="px-4 py-2 bg-swa-blue hover:bg-swa-blue-light text-white text-sm font-medium rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue"
          >
            Update Status
          </button>
        </div>
      </div>

      {/* Meta row: phase, owner, dates */}
      <dl className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-400">
        {workstream.phase != null && (
          <div className="flex gap-1.5">
            <dt className="text-slate-500">Phase:</dt>
            <dd className="text-slate-300 font-medium">{workstream.phase}</dd>
          </div>
        )}
        <div className="flex gap-1.5">
          <dt className="text-slate-500">Start:</dt>
          <dd className="text-slate-300">{formatDate(workstream.start_date)}</dd>
        </div>
        <div className="flex gap-1.5">
          <dt className="text-slate-500">Target:</dt>
          <dd className="text-slate-300">
            {formatDate(workstream.target_completion_date)}
          </dd>
        </div>
        {workstream.owner_id != null && (
          <div className="flex gap-1.5">
            <dt className="text-slate-500">Owner:</dt>
            <dd className="text-slate-300">{workstream.owner_id}</dd>
          </div>
        )}
      </dl>

      {/* Progress bar */}
      <div className="space-y-1.5">
        <div className="flex justify-between items-center">
          <span className="text-xs text-slate-500">Progress</span>
          <span className="text-xs font-semibold text-slate-300">{progress}%</span>
        </div>
        <ProgressBar
          value={progress}
          label={`${workstream.name} overall progress`}
        />
      </div>

      {/* Description */}
      {workstream.description != null && (
        <p className="text-sm text-slate-400 leading-relaxed">
          {workstream.description}
        </p>
      )}
    </header>
  );
}

export default WorkstreamHeader;
