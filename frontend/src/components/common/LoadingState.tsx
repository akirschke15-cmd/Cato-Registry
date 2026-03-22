// Skeleton loader that mirrors the dashboard layout:
// 3 summary card skeletons + a grid of workstream card skeletons.
// Uses shimmer animation for a premium loading feel.
function LoadingState() {
  return (
    <div className="space-y-6" aria-label="Loading dashboard" aria-busy="true">
      {/* Health summary skeleton — 3 glass cards */}
      <div className="grid grid-cols-3 gap-4">
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            className="bg-slate-800/30 backdrop-blur-xl border border-white/[0.06] rounded-xl p-5"
          >
            <div className="skeleton-shimmer h-10 w-10 rounded-full mb-3" />
            <div className="skeleton-shimmer h-8 w-12 rounded mb-2" />
            <div className="skeleton-shimmer h-3 w-20 rounded" />
          </div>
        ))}
      </div>

      {/* Workstream grid skeleton — 6 glass cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div
            key={i}
            className="bg-slate-800/30 backdrop-blur-xl border border-white/[0.06] rounded-xl p-5 space-y-4"
          >
            {/* Card header row */}
            <div className="flex items-center justify-between">
              <div className="skeleton-shimmer h-4 w-36 rounded" />
              <div className="skeleton-shimmer h-4 w-16 rounded-full" />
            </div>

            {/* Health row */}
            <div className="flex items-center gap-2">
              <div className="skeleton-shimmer w-2.5 h-2.5 rounded-full" />
              <div className="skeleton-shimmer h-3 w-16 rounded" />
            </div>

            {/* Progress bar */}
            <div className="skeleton-shimmer h-1 w-full rounded-full" />

            {/* Owner row */}
            <div className="flex gap-2 items-center">
              <div className="skeleton-shimmer w-5 h-5 rounded-full" />
              <div className="skeleton-shimmer h-3 w-20 rounded" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default LoadingState;
