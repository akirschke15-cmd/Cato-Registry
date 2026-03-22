interface AiSummary {
  text: string;
  key_risks: string[];
  recommendations: string[];
}

interface ExecutiveSummaryProps {
  summary?: AiSummary;
  loading?: boolean;
  onGenerate?: () => void;
  generatedAt?: string;
  confidenceScore?: number;
}

// ---- Skeleton ---------------------------------------------------------------

function SummarySkeleton() {
  return (
    <div className="space-y-3" aria-label="Loading executive summary">
      {[100, 83, 67, 100, 75].map((width, i) => (
        <div
          key={i}
          className="skeleton-shimmer rounded-md"
          style={{ height: "14px", width: `${width}%` }}
        />
      ))}
    </div>
  );
}

// ---- Confidence bar ---------------------------------------------------------

function ConfidenceBar({ score }: { score: number }) {
  const clamped = Math.min(100, Math.max(0, score));
  const colorClass =
    clamped >= 80
      ? "bg-gradient-to-r from-success/80 to-success shadow-[0_0_8px_rgba(34,197,94,0.4)]"
      : clamped >= 60
        ? "bg-gradient-to-r from-warning/80 to-warning shadow-[0_0_8px_rgba(255,191,0,0.4)]"
        : "bg-gradient-to-r from-error/80 to-error shadow-[0_0_8px_rgba(200,16,46,0.4)]";

  return (
    <div className="flex items-center gap-2.5" aria-label={`Confidence: ${clamped}%`}>
      <span className="text-[11px] text-slate-600 uppercase tracking-wider">Confidence</span>
      <div
        className="w-20 h-1 bg-white/[0.06] rounded-full overflow-hidden"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={`h-full rounded-full transition-all duration-700 ease-out ${colorClass}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      <span className="text-[11px] font-mono text-slate-500">{clamped}%</span>
    </div>
  );
}

// ---- Main component ---------------------------------------------------------

function ExecutiveSummary({
  summary,
  loading = false,
  onGenerate,
  generatedAt,
  confidenceScore,
}: ExecutiveSummaryProps) {
  const hasSummary = summary != null;

  return (
    <section
      // Animated gradient border wrapper
      className="relative rounded-xl p-px overflow-hidden animate-fade-in"
      style={{
        background: "linear-gradient(135deg, rgba(48,76,178,0.5) 0%, rgba(42,48,80,0.2) 40%, rgba(255,191,0,0.2) 100%)",
        backgroundSize: "200% 200%",
        animation: "gradient-rotate 6s ease infinite",
      }}
      aria-label="Executive Summary"
    >
      {/* Inner glass card */}
      <div className="bg-slate-900/70 backdrop-blur-xl rounded-[11px] p-6 h-full">
        {/* Header */}
        <div className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-2.5">
            {/* Sparkle / AI icon with animated shimmer badge */}
            <div className="relative">
              <svg
                className="w-4 h-4 text-swa-gold"
                viewBox="0 0 24 24"
                fill="currentColor"
                aria-hidden="true"
              >
                <path d="M12 2l2.4 7.4H22l-6.2 4.5 2.4 7.4L12 17l-6.2 4.3 2.4-7.4L2 9.4h7.6z" />
              </svg>
            </div>
            <h2 className="text-sm font-semibold text-slate-100 tracking-tight">
              Executive Summary
            </h2>
            {/* Shimmer AI badge */}
            <span className="relative inline-flex items-center text-[10px] px-2 py-0.5 rounded-full bg-swa-blue/15 text-swa-blue-light font-semibold uppercase tracking-wider border border-swa-blue/20 overflow-hidden">
              <span className="relative z-10">AI</span>
              <span className="absolute inset-0 animate-shimmer opacity-50" aria-hidden="true" />
            </span>
          </div>

          <button
            type="button"
            onClick={onGenerate}
            disabled={loading}
            className={[
              "px-3 py-1.5 text-white text-xs font-medium rounded-lg",
              "bg-gradient-to-r from-swa-blue to-swa-blue-light",
              "hover:from-swa-blue-light hover:to-swa-blue",
              "shadow-glow-sm hover:shadow-glow-md",
              "disabled:opacity-40 disabled:cursor-not-allowed",
              "transition-all duration-200",
              "flex items-center gap-1.5",
            ].join(" ")}
            aria-busy={loading}
          >
            {loading ? (
              <>
                <svg
                  className="w-3.5 h-3.5 animate-spin"
                  fill="none"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8v8H4z"
                  />
                </svg>
                Generating...
              </>
            ) : hasSummary ? (
              "Refresh Summary"
            ) : (
              "Generate Summary"
            )}
          </button>
        </div>

        {/* Content */}
        {loading ? (
          <SummarySkeleton />
        ) : hasSummary ? (
          <div className="space-y-5">
            {/* Summary text */}
            <p className="text-sm text-slate-300 leading-[1.75]">{summary.text}</p>

            {/* Key risks — subtle red-tinted glass */}
            {summary.key_risks.length > 0 && (
              <div className="rounded-lg bg-error/[0.05] border border-error/10 p-4">
                <h3 className="text-[10px] font-semibold text-slate-500 uppercase tracking-[0.1em] mb-3">
                  Key Risks
                </h3>
                <ul className="space-y-2.5" aria-label="Key risks">
                  {summary.key_risks.map((risk, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2.5 text-sm text-slate-300"
                    >
                      <span
                        className="mt-1.5 w-1 h-1 rounded-full bg-error/70 flex-shrink-0"
                        aria-hidden="true"
                      />
                      {risk}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Recommendations — subtle blue-tinted glass */}
            {summary.recommendations.length > 0 && (
              <div className="rounded-lg bg-swa-blue/[0.05] border border-swa-blue/10 p-4">
                <h3 className="text-[10px] font-semibold text-slate-500 uppercase tracking-[0.1em] mb-3">
                  Recommendations
                </h3>
                <ul className="space-y-2.5" aria-label="Recommendations">
                  {summary.recommendations.map((rec, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2.5 text-sm text-slate-300"
                    >
                      <span
                        className="mt-1.5 w-1 h-1 rounded-full bg-swa-blue-light/70 flex-shrink-0"
                        aria-hidden="true"
                      />
                      {rec}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Footer: timestamp + confidence */}
            <div className="flex items-center justify-between pt-3 border-t border-white/[0.06] gap-4 flex-wrap">
              {generatedAt != null && (
                <p className="text-[11px] text-slate-700">
                  {generatedAt}
                </p>
              )}
              {confidenceScore != null && (
                <ConfidenceBar score={confidenceScore} />
              )}
            </div>
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-sm text-slate-500 leading-relaxed">
              No summary generated yet. Click &ldquo;Generate Summary&rdquo; to create an
              AI-assisted overview of all workstreams.
            </p>
          </div>
        )}
      </div>
    </section>
  );
}

export default ExecutiveSummary;
