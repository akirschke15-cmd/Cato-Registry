import { useState } from "react";

// Placeholder skeleton shown while the AI is generating a response.
function InsightsSkeleton() {
  return (
    <div className="space-y-3 animate-pulse" aria-label="Generating AI analysis">
      <div className="h-4 bg-navy-lighter rounded w-3/4" />
      <div className="h-4 bg-navy-lighter rounded w-full" />
      <div className="h-4 bg-navy-lighter rounded w-5/6" />
      <div className="h-4 bg-navy-lighter rounded w-2/3" />
      <div className="h-4 bg-navy-lighter rounded w-full" />
      <div className="h-4 bg-navy-lighter rounded w-4/5" />
    </div>
  );
}

interface InsightsDisplayProps {
  content: string;
}

function InsightsDisplay({ content }: InsightsDisplayProps) {
  return (
    <div className="prose prose-sm prose-invert max-w-none">
      <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-line">
        {content}
      </p>
    </div>
  );
}

function AIInsights() {
  const [status, setStatus] = useState<"idle" | "loading" | "done" | "error">(
    "idle"
  );
  const [insights, setInsights] = useState<string | null>(null);

  // Simulates calling the AI analysis endpoint. The real integration will
  // call POST /workstreams/{id}/analyze and stream back the result.
  async function handleGenerate() {
    setStatus("loading");
    setInsights(null);

    try {
      // Simulate network latency — replaced by real API call in Task 009.
      await new Promise<void>((resolve) => setTimeout(resolve, 1500));

      // Placeholder response until the backend endpoint is wired.
      setInsights(
        "AI analysis is not yet connected to the backend. Once the AI pipeline " +
          "(Task 009) is complete, this panel will display Claude-generated insights " +
          "including health trends, schedule risk projections, dependency alerts, " +
          "and recommended next actions based on recent status entries."
      );
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  return (
    <div className="space-y-4">
      {/* Header row */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-200">
            AI-Assisted Analysis
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Powered by Claude — analyzes recent status entries, milestones, and
            risk flags.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleGenerate()}
          disabled={status === "loading"}
          className="px-3 py-1.5 bg-swa-blue hover:bg-swa-blue-light disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-medium rounded-md transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue"
        >
          {status === "loading" ? "Generating..." : "Generate AI Analysis"}
        </button>
      </div>

      {/* Content area */}
      <div className="bg-navy-light rounded-lg border border-navy-lighter p-5 min-h-[200px] flex flex-col">
        {status === "idle" && (
          <div className="flex flex-col items-center justify-center flex-1 py-8 text-center">
            <div className="w-12 h-12 rounded-full bg-swa-blue/10 flex items-center justify-center mb-4">
              <svg
                className="w-6 h-6 text-swa-blue-light"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={1.5}
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z"
                />
              </svg>
            </div>
            <p className="text-sm text-slate-300 font-medium mb-1">
              No analysis generated yet
            </p>
            <p className="text-xs text-slate-500">
              Click "Generate AI Analysis" to get Claude-powered insights for
              this workstream.
            </p>
          </div>
        )}

        {status === "loading" && <InsightsSkeleton />}

        {status === "done" && insights != null && (
          <InsightsDisplay content={insights} />
        )}

        {status === "error" && (
          <div className="flex flex-col items-center justify-center flex-1 py-8 text-center">
            <p className="text-sm text-error mb-2">
              Unable to generate AI summary.
            </p>
            <p className="text-xs text-slate-500">
              Try again or contact support if the issue persists.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default AIInsights;
