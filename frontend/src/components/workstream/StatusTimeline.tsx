import type { StatusEntry } from "@/types/workstream";

interface StatusTimelineProps {
  statusEntries: StatusEntry[];
}

function formatDateTime(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function StatusEntryCard({ entry }: { entry: StatusEntry }) {
  const displayDate = entry.status_at ?? entry.created_at;

  return (
    <article
      className="relative pl-6 pb-6"
      aria-label={`Status update ${formatDateTime(displayDate)}`}
    >
      {/* Timeline connector line */}
      <span
        className="absolute left-0 top-2 bottom-0 w-px bg-navy-lighter"
        aria-hidden="true"
      />
      {/* Timeline dot */}
      <span
        className="absolute left-[-4px] top-2 w-2.5 h-2.5 rounded-full bg-swa-blue border-2 border-navy"
        aria-hidden="true"
      />

      <div className="bg-navy-light rounded-lg border border-navy-lighter p-4 space-y-3 ml-4">
        {/* Date row + progress */}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <time
            dateTime={displayDate}
            className="text-xs text-slate-500 font-medium"
          >
            {formatDateTime(displayDate)}
          </time>
          <span className="text-sm font-semibold text-slate-300">
            {entry.progress_percentage}% complete
          </span>
        </div>

        {/* Summary */}
        <p className="text-sm text-slate-200 leading-relaxed">{entry.summary}</p>

        {/* Blockers */}
        {entry.blockers.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">
              Blockers
            </p>
            <ul className="flex flex-wrap gap-1.5">
              {entry.blockers.map((blocker, idx) => (
                <li
                  key={idx}
                  className="text-xs bg-error/15 text-error px-2 py-0.5 rounded-full"
                >
                  {blocker}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Next steps */}
        {entry.next_steps.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-1.5">
              Next Steps
            </p>
            <ul className="space-y-0.5">
              {entry.next_steps.map((step, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-swa-blue mt-1 flex-shrink-0" aria-hidden="true">
                    ›
                  </span>
                  <span className="text-sm text-slate-300">{step}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </article>
  );
}

function StatusTimeline({ statusEntries }: StatusTimelineProps) {
  if (statusEntries.length === 0) {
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
              d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
        </div>
        <p className="text-sm font-medium text-slate-300 mb-1">No status updates</p>
        <p className="text-xs text-slate-500">
          No status updates yet. Post your first update.
        </p>
      </div>
    );
  }

  // Most recent at top — sort descending by status_at or created_at
  const sorted = [...statusEntries].sort((a, b) => {
    const dateA = new Date(a.status_at ?? a.created_at).getTime();
    const dateB = new Date(b.status_at ?? b.created_at).getTime();
    return dateB - dateA;
  });

  return (
    <section aria-label="Status history timeline" className="space-y-0">
      {sorted.map((entry) => (
        <StatusEntryCard key={entry.id} entry={entry} />
      ))}
    </section>
  );
}

export default StatusTimeline;
