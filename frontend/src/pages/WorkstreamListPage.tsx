import { Link } from "react-router-dom";
import { useWorkstreams } from "@/hooks/useWorkstreams";
import LoadingState from "@/components/common/LoadingState";
import ErrorState from "@/components/common/ErrorState";
import EmptyState from "@/components/common/EmptyState";
import Badge from "@/components/ui/Badge";
import ProgressBar from "@/components/ui/ProgressBar";
import HealthDot from "@/components/ui/HealthDot";
import { GLASS_CARD } from "@/lib/utils";
import { STATUS_VARIANT, STATUS_LABEL, HEALTH_LABEL } from "@/lib/colors";

function WorkstreamListPage() {
  const { workstreams, loading, error, refetch } = useWorkstreams();

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={refetch} />;
  if (workstreams.length === 0) {
    return (
      <EmptyState
        title="No workstreams"
        description="No workstreams have been created yet."
      />
    );
  }

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <p className="text-[11px] text-slate-600 uppercase tracking-widest">
          {workstreams.length} workstream{workstreams.length !== 1 && "s"}
        </p>
      </div>

      {/* Table — glassmorphism card wrapper */}
      <div className={`${GLASS_CARD} overflow-hidden`}>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-white/[0.05]">
              <th className="px-5 py-3.5 font-medium text-[11px] text-slate-600 uppercase tracking-widest">Workstream</th>
              <th className="px-5 py-3.5 font-medium text-[11px] text-slate-600 uppercase tracking-widest">Status</th>
              <th className="px-5 py-3.5 font-medium text-[11px] text-slate-600 uppercase tracking-widest">Health</th>
              <th className="px-5 py-3.5 font-medium text-[11px] text-slate-600 uppercase tracking-widest">Phase</th>
              <th className="px-5 py-3.5 font-medium text-[11px] text-slate-600 uppercase tracking-widest w-48">Progress</th>
            </tr>
          </thead>
          <tbody>
            {workstreams.map((ws, idx) => (
              <tr
                key={ws.id}
                className="border-b border-white/[0.04] last:border-0 hover:bg-white/[0.02] transition-colors duration-150 animate-slide-in"
                style={{ animationDelay: `${idx * 0.05}s` }}
              >
                <td className="px-5 py-4">
                  <Link
                    to={`/workstreams/${ws.id}`}
                    className="text-slate-200 hover:text-swa-blue-light font-medium transition-colors duration-150"
                  >
                    {ws.name}
                  </Link>
                  {ws.description && (
                    <p className="text-slate-600 text-xs mt-0.5 line-clamp-1">
                      {ws.description}
                    </p>
                  )}
                </td>
                <td className="px-5 py-4">
                  <Badge variant={STATUS_VARIANT[ws.status]} size="sm">
                    {STATUS_LABEL[ws.status]}
                  </Badge>
                </td>
                <td className="px-5 py-4">
                  <span className="flex items-center gap-2">
                    <HealthDot health={ws.current_health} />
                    <span className="text-slate-400 capitalize text-xs">{HEALTH_LABEL[ws.current_health]}</span>
                  </span>
                </td>
                <td className="px-5 py-4 text-slate-500 text-xs">
                  {ws.phase ?? "—"}
                </td>
                <td className="px-5 py-4">
                  <ProgressBar value={0} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default WorkstreamListPage;
