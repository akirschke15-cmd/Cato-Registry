import { formatDistanceToNow } from "date-fns";
import { Link } from "react-router-dom";
import type { HealthColor } from "@/types/workstream";
import { GLASS_CARD } from "@/lib/utils";

export interface Activity {
  workstream_name: string;
  // Optional fields added so callers can supply richer context when available.
  workstream_id?: string;
  workstream_health?: HealthColor;
  summary: string;
  created_at: string;
  author: string;
}

interface RecentActivitiesProps {
  activities: Activity[];
  onViewAll?: () => void;
}

const MAX_DISPLAYED = 10;

// Timeline dot color keyed on workstream health
const HEALTH_DOT: Record<HealthColor, string> = {
  green: "bg-success",
  yellow: "bg-warning",
  red: "bg-error",
};

function formatRelativeTime(isoString: string): string {
  try {
    return formatDistanceToNow(new Date(isoString), { addSuffix: true });
  } catch {
    // Malformed date — return the raw string rather than crashing.
    return isoString;
  }
}

function ActivityItem({ activity, isLast }: { activity: Activity; isLast: boolean }) {
  const dotClass =
    activity.workstream_health != null
      ? HEALTH_DOT[activity.workstream_health]
      : "bg-slate-600";

  const workstreamNameNode =
    activity.workstream_id != null ? (
      <Link
        to={`/workstreams/${activity.workstream_id}`}
        className="text-xs font-semibold text-swa-blue-light hover:text-swa-blue transition-colors"
      >
        {activity.workstream_name}
      </Link>
    ) : (
      <span className="text-xs font-semibold text-swa-blue-light">
        {activity.workstream_name}
      </span>
    );

  return (
    <li className="relative flex gap-4 py-3 group">
      {/* Timeline vertical line — extends through all but last item */}
      {!isLast && (
        <div
          className="absolute left-[13px] top-10 bottom-0 w-px bg-white/[0.05]"
          aria-hidden="true"
        />
      )}

      {/* Timeline dot */}
      <div className="flex-shrink-0 relative z-10 mt-0.5">
        {/* Avatar-style initial with colored dot indicator */}
        <div
          className="w-7 h-7 rounded-full bg-swa-blue/10 border border-swa-blue/20 flex items-center justify-center"
          aria-hidden="true"
        >
          <span className="text-[10px] font-bold text-swa-blue-light uppercase">
            {activity.author.charAt(0)}
          </span>
        </div>
        {/* Health color dot */}
        <span
          className={`absolute -bottom-0.5 -right-0.5 w-2 h-2 rounded-full ${dotClass} border border-slate-900`}
          aria-hidden="true"
        />
      </div>

      {/* Content */}
      <div className="flex-1 min-w-0 hover:opacity-90 transition-opacity duration-150">
        <div className="flex items-baseline justify-between gap-2 flex-wrap">
          {workstreamNameNode}
          <span className="text-[11px] text-slate-700 font-mono tabular-nums ml-auto flex-shrink-0">
            {formatRelativeTime(activity.created_at)}
          </span>
        </div>
        <p className="text-sm text-slate-400 mt-0.5 line-clamp-2 leading-relaxed">
          {activity.summary}
        </p>
        <p className="text-[11px] text-slate-600 mt-0.5">{activity.author}</p>
      </div>
    </li>
  );
}

function RecentActivities({ activities, onViewAll }: RecentActivitiesProps) {
  const displayed = activities.slice(0, MAX_DISPLAYED);

  return (
    <section
      className={`${GLASS_CARD} p-6 animate-fade-in delay-200`}
      aria-label="Recent Activities"
    >
      <h2 className="text-sm font-semibold text-slate-200 mb-5 tracking-tight">
        Recent Activity
      </h2>

      {displayed.length === 0 ? (
        <p className="text-sm text-slate-600 py-4 text-center">
          No recent activity to show.
        </p>
      ) : (
        <>
          <ul aria-label="Activity feed" className="relative">
            {displayed.map((activity, idx) => (
              <ActivityItem
                key={idx}
                activity={activity}
                isLast={idx === displayed.length - 1}
              />
            ))}
          </ul>

          {(activities.length > MAX_DISPLAYED || onViewAll != null) && (
            <div className="mt-4 pt-3 border-t border-white/[0.04] text-right">
              <button
                type="button"
                onClick={onViewAll}
                className="text-xs text-slate-600 hover:text-swa-blue-light transition-colors duration-150 font-medium"
              >
                View all activity
              </button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

export default RecentActivities;
