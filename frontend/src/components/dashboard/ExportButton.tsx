import { useRef, useState } from "react";
import { apiClient } from "@/lib/api";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

type ExportFormat = "pdf" | "ppt" | "copy";

interface ExportState {
  loading: ExportFormat | null;
  error: string | null;
  copied: boolean;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function fetchExportData(): Promise<unknown> {
  const resp = await apiClient.get("/export/data");
  return resp.data;
}

async function fetchPptData(): Promise<unknown> {
  const resp = await apiClient.get("/export/ppt-data");
  return resp.data;
}

async function fetchPdfHtml(): Promise<string> {
  const resp = await apiClient.post("/export/generate-pdf", null, {
    responseType: "text",
  });
  return resp.data as string;
}

function openPdfInBrowser(html: string): void {
  const blob = new Blob([html], { type: "text/html" });
  const url = URL.createObjectURL(blob);
  const win = window.open(url, "_blank");
  if (win != null) {
    // Revoke the object URL after the new tab has loaded so we don't leak memory.
    win.addEventListener("load", () => URL.revokeObjectURL(url), { once: true });
  }
}

function buildSummaryText(exportData: unknown): string {
  // Defensively extract summary stats from the export payload.
  const data = (exportData as { data?: { summary_stats?: Record<string, unknown>; recommendations?: string[] } })?.data;
  const stats = data?.summary_stats;
  const recommendations = data?.recommendations ?? [];

  if (stats == null) {
    return "Waypoint Program Status — export data unavailable.";
  }

  const lines: string[] = [
    `Waypoint Program Status — ${new Date().toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })}`,
    "",
    `Total workstreams: ${stats["total_workstreams"] ?? "—"}`,
    `Green (on track): ${stats["green_count"] ?? "—"}`,
    `Yellow (at risk): ${stats["yellow_count"] ?? "—"}`,
    `Red (blocked): ${stats["red_count"] ?? "—"}`,
    `Average progress: ${typeof stats["avg_progress_pct"] === "number" ? Math.round(stats["avg_progress_pct"]) : "—"}%`,
    `Active risks: ${stats["active_risk_count"] ?? "—"}`,
    "",
    "Recommendations:",
    ...((recommendations as string[]).map((r, i) => `${i + 1}. ${r}`)),
  ];

  return lines.join("\n");
}

function buildPptInstructions(pptData: unknown): string {
  const data = (pptData as { data?: { slide_count?: number; generated_at?: string } })?.data;
  const slideCount = data?.slide_count ?? 6;
  const generatedAt = data?.generated_at ?? new Date().toISOString();

  return [
    "PowerPoint Export Instructions",
    "================================",
    "",
    `Generated: ${new Date(generatedAt).toLocaleString()}`,
    `Slides: ${slideCount}`,
    "",
    "To generate the PowerPoint presentation:",
    "1. Copy the JSON structure below (or use the /api/v1/export/ppt-data endpoint directly)",
    "2. Pass the slide data to the SWA PPT template skill",
    "3. The skill will render each slide using the SWA corporate template",
    "",
    "Slide structure has been copied to your clipboard as JSON.",
    "Each slide includes: title, subtitle, content_type, content, and presenter notes.",
  ].join("\n");
}

// ---------------------------------------------------------------------------
// ExportButton component
// ---------------------------------------------------------------------------

function ExportButton() {
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<ExportState>({
    loading: null,
    error: null,
    copied: false,
  });
  const menuRef = useRef<HTMLDivElement>(null);

  const setLoading = (format: ExportFormat | null) =>
    setState((s) => ({ ...s, loading: format, error: null }));

  const setError = (msg: string) =>
    setState((s) => ({ ...s, loading: null, error: msg }));

  const handleExportPdf = async () => {
    setOpen(false);
    setLoading("pdf");
    try {
      const html = await fetchPdfHtml();
      openPdfInBrowser(html);
    } catch {
      setError("Failed to generate PDF. Please try again.");
    } finally {
      setLoading(null);
    }
  };

  const handleExportPpt = async () => {
    setOpen(false);
    setLoading("ppt");
    try {
      const pptData = await fetchPptData();
      const instructions = buildPptInstructions(pptData);
      const jsonStr = JSON.stringify((pptData as { data?: unknown })?.data ?? pptData, null, 2);

      // Copy JSON to clipboard for use with the PPT skill.
      await navigator.clipboard.writeText(jsonStr);

      // Show instructions in an alert — in production this would open a modal.
      alert(instructions);
    } catch {
      setError("Failed to fetch PowerPoint data. Please try again.");
    } finally {
      setLoading(null);
    }
  };

  const handleCopySummary = async () => {
    setOpen(false);
    setLoading("copy");
    try {
      const exportData = await fetchExportData();
      const summary = buildSummaryText(exportData);
      await navigator.clipboard.writeText(summary);
      setState((s) => ({ ...s, loading: null, copied: true }));
      // Reset copied indicator after 2 seconds.
      setTimeout(() => setState((s) => ({ ...s, copied: false })), 2000);
    } catch {
      setError("Failed to copy summary. Please try again.");
    } finally {
      setState((s) => ({ ...s, loading: s.loading === "copy" ? null : s.loading }));
    }
  };

  const isLoading = state.loading != null;

  return (
    <div className="relative" ref={menuRef}>
      {/* Trigger button — ghost style with subtle border */}
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        disabled={isLoading}
        className={[
          "flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-medium",
          "border border-white/[0.1] text-slate-300",
          "hover:bg-white/[0.04] hover:border-white/[0.18] hover:text-slate-100",
          "transition-all duration-200",
          "focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue/50",
          "disabled:opacity-40 disabled:cursor-not-allowed",
        ].join(" ")}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="Export options"
      >
        {isLoading ? (
          <svg
            className="w-4 h-4 animate-spin"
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
              d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
            />
          </svg>
        ) : state.copied ? (
          <svg
            className="w-4 h-4 text-success"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        ) : (
          <svg
            className="w-4 h-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
            />
          </svg>
        )}
        <span>{state.copied ? "Copied!" : "Export"}</span>
        {!isLoading && (
          <svg
            className={`w-3 h-3 transition-transform duration-200 ${open ? "rotate-180" : ""}`}
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        )}
      </button>

      {/* Dropdown menu — glassmorphism */}
      {open && (
        <div
          role="menu"
          className="absolute right-0 top-full mt-1.5 w-52 bg-slate-900/90 backdrop-blur-xl border border-white/[0.08] rounded-xl shadow-[0_8px_32px_rgba(0,0,0,0.5)] z-20 overflow-hidden animate-fade-in"
        >
          <button
            type="button"
            role="menuitem"
            onClick={handleExportPdf}
            className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-slate-400 hover:bg-white/[0.04] hover:text-slate-200 transition-all duration-150 text-left"
          >
            <svg
              className="w-4 h-4 text-slate-600 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            Export as PDF
          </button>

          <div className="border-t border-white/[0.05]" />

          <button
            type="button"
            role="menuitem"
            onClick={handleExportPpt}
            className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-slate-400 hover:bg-white/[0.04] hover:text-slate-200 transition-all duration-150 text-left"
          >
            <svg
              className="w-4 h-4 text-slate-600 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"
              />
            </svg>
            Export as PowerPoint
          </button>

          <div className="border-t border-white/[0.05]" />

          <button
            type="button"
            role="menuitem"
            onClick={handleCopySummary}
            className="w-full flex items-center gap-3 px-4 py-2.5 text-sm text-slate-400 hover:bg-white/[0.04] hover:text-slate-200 transition-all duration-150 text-left"
          >
            <svg
              className="w-4 h-4 text-slate-600 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={1.5}
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
              />
            </svg>
            Copy Summary
          </button>
        </div>
      )}

      {/* Click-outside to close */}
      {open && (
        <div
          className="fixed inset-0 z-10"
          aria-hidden="true"
          onClick={() => setOpen(false)}
        />
      )}

      {/* Error toast */}
      {state.error != null && (
        <div
          role="alert"
          className="absolute right-0 top-full mt-2 w-64 bg-error/[0.08] backdrop-blur-md border border-error/20 rounded-lg px-3 py-2 text-xs text-error z-20"
        >
          {state.error}
          <button
            type="button"
            onClick={() => setState((s) => ({ ...s, error: null }))}
            className="ml-2 underline hover:no-underline opacity-70 hover:opacity-100 transition-opacity"
          >
            Dismiss
          </button>
        </div>
      )}
    </div>
  );
}

export default ExportButton;
