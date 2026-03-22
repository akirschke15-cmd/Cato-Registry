import { useMemo } from "react";
import type { HealthColor } from "@/types/workstream";
import type { HealthSnapshot } from "@/components/dashboard/HealthTrendChart";
import { generateMockTrends } from "@/components/dashboard/HealthTrendChart";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface HealthTrendLineProps {
  workstreamName: string;
  snapshots?: HealthSnapshot[];
  days?: number;
}

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const PADDING = { top: 12, right: 8, bottom: 24, left: 32 };
const HEIGHT = 120;
const WIDTH = 400;

const HEALTH_FILL: Record<HealthColor, string> = {
  green: "rgba(34,197,94,0.15)",
  yellow: "rgba(255,191,0,0.15)",
  red: "rgba(200,16,46,0.15)",
};

const HEALTH_STROKE: Record<HealthColor, string> = {
  green: "#22C55E",
  yellow: "#FFBF00",
  red: "#C8102E",
};

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function buildLinePath(
  snapshots: HealthSnapshot[],
  minDate: number,
  maxDate: number
): string {
  const drawW = WIDTH - PADDING.left - PADDING.right;
  const drawH = HEIGHT - PADDING.top - PADDING.bottom;

  return snapshots
    .map((s, i) => {
      const t = new Date(s.date).getTime();
      const x = PADDING.left + ((t - minDate) / (maxDate - minDate || 1)) * drawW;
      const y = PADDING.top + (1 - s.score) * drawH;
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

function buildAreaPath(
  snapshots: HealthSnapshot[],
  minDate: number,
  maxDate: number
): string {
  const drawW = WIDTH - PADDING.left - PADDING.right;
  const drawH = HEIGHT - PADDING.top - PADDING.bottom;
  const baseline = PADDING.top + drawH;

  const pts = snapshots.map((s) => {
    const t = new Date(s.date).getTime();
    const x = PADDING.left + ((t - minDate) / (maxDate - minDate || 1)) * drawW;
    const y = PADDING.top + (1 - s.score) * drawH;
    return { x, y };
  });

  if (pts.length === 0) return "";

  const linePath = pts
    .map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`)
    .join(" ");
  const first = pts[0];
  const last = pts[pts.length - 1];

  return `${linePath} L${last.x.toFixed(1)},${baseline} L${first.x.toFixed(1)},${baseline} Z`;
}

// ---------------------------------------------------------------------------
// HealthTrendLine component
// ---------------------------------------------------------------------------

function HealthTrendLine({
  workstreamName,
  snapshots,
  days = 30,
}: HealthTrendLineProps) {
  // Fall back to generated mock data when snapshots are not yet available.
  const effectiveSnapshots: HealthSnapshot[] = useMemo(() => {
    if (snapshots != null && snapshots.length > 0) return snapshots;
    const mockTrends = generateMockTrends(days);
    const match = mockTrends.find((t) => t.workstream_name === workstreamName);
    // If no exact name match, use a generic generated trend.
    return match?.snapshots ?? mockTrends[0]?.snapshots ?? [];
  }, [snapshots, workstreamName, days]);

  const { minDate, maxDate } = useMemo(() => {
    const times = effectiveSnapshots.map((s) => new Date(s.date).getTime());
    return {
      minDate: Math.min(...times),
      maxDate: Math.max(...times),
    };
  }, [effectiveSnapshots]);

  // Use the most recent snapshot's health color for the fill gradient.
  const latestHealth: HealthColor =
    effectiveSnapshots[effectiveSnapshots.length - 1]?.health ?? "green";
  const latestScore =
    effectiveSnapshots[effectiveSnapshots.length - 1]?.score ?? 0;

  // X-axis ticks: start, mid, end dates.
  const xTicks = useMemo(() => {
    const first = new Date(minDate);
    const mid = new Date((minDate + maxDate) / 2);
    const last = new Date(maxDate);
    return [first, mid, last];
  }, [minDate, maxDate]);

  const linePath = buildLinePath(effectiveSnapshots, minDate, maxDate);
  const areaPath = buildAreaPath(effectiveSnapshots, minDate, maxDate);

  const scoreToY = (score: number): number =>
    PADDING.top + (1 - score) * (HEIGHT - PADDING.top - PADDING.bottom);

  const greenY = scoreToY(0.75);
  const yellowY = scoreToY(0.5);
  const drawH = HEIGHT - PADDING.top - PADDING.bottom;

  const isMockData = snapshots == null || snapshots.length === 0;

  return (
    <div
      className="bg-navy-light rounded-lg border border-navy-lighter p-5"
      aria-label={`Health trend for ${workstreamName}`}
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-slate-300">Health Trend</h3>
        <div className="flex items-center gap-3">
          {isMockData && (
            <span className="text-xs text-slate-500 italic">sample data</span>
          )}
          <span className="text-xs text-slate-400">
            Current:{" "}
            <span
              className={
                latestHealth === "green"
                  ? "text-success font-semibold"
                  : latestHealth === "yellow"
                    ? "text-warning font-semibold"
                    : "text-error font-semibold"
              }
            >
              {latestScore.toFixed(2)}
            </span>
          </span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="w-full"
        style={{ height: HEIGHT }}
        aria-hidden="true"
      >
        {/* Background health zones */}
        {/* Green zone */}
        <rect
          x={PADDING.left}
          y={PADDING.top}
          width={WIDTH - PADDING.left - PADDING.right}
          height={greenY - PADDING.top}
          fill="rgba(34,197,94,0.06)"
        />
        {/* Yellow zone */}
        <rect
          x={PADDING.left}
          y={greenY}
          width={WIDTH - PADDING.left - PADDING.right}
          height={yellowY - greenY}
          fill="rgba(255,191,0,0.06)"
        />
        {/* Red zone */}
        <rect
          x={PADDING.left}
          y={yellowY}
          width={WIDTH - PADDING.left - PADDING.right}
          height={PADDING.top + drawH - yellowY}
          fill="rgba(200,16,46,0.06)"
        />

        {/* Threshold lines */}
        <line
          x1={PADDING.left}
          y1={greenY}
          x2={WIDTH - PADDING.right}
          y2={greenY}
          stroke="#22C55E"
          strokeWidth={0.75}
          strokeDasharray="3 2"
          opacity={0.4}
        />
        <line
          x1={PADDING.left}
          y1={yellowY}
          x2={WIDTH - PADDING.right}
          y2={yellowY}
          stroke="#FFBF00"
          strokeWidth={0.75}
          strokeDasharray="3 2"
          opacity={0.4}
        />

        {/* Y-axis labels */}
        <text x={PADDING.left - 4} y={PADDING.top + 4} textAnchor="end" fontSize={8} fill="#64748B">
          1.0
        </text>
        <text x={PADDING.left - 4} y={greenY + 4} textAnchor="end" fontSize={8} fill="#22C55E">
          .75
        </text>
        <text x={PADDING.left - 4} y={yellowY + 4} textAnchor="end" fontSize={8} fill="#FFBF00">
          .50
        </text>
        <text
          x={PADDING.left - 4}
          y={PADDING.top + drawH + 4}
          textAnchor="end"
          fontSize={8}
          fill="#64748B"
        >
          0
        </text>

        {/* Area fill */}
        <path d={areaPath} fill={HEALTH_FILL[latestHealth]} />

        {/* Line */}
        <path
          d={linePath}
          fill="none"
          stroke={HEALTH_STROKE[latestHealth]}
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {/* Terminal dot */}
        {effectiveSnapshots.length > 0 && (() => {
          const last = effectiveSnapshots[effectiveSnapshots.length - 1];
          const t = new Date(last.date).getTime();
          const drawW = WIDTH - PADDING.left - PADDING.right;
          const x = PADDING.left + ((t - minDate) / (maxDate - minDate || 1)) * drawW;
          const y = scoreToY(last.score);
          return (
            <circle
              cx={x}
              cy={y}
              r={3.5}
              fill={HEALTH_STROKE[latestHealth]}
              stroke="#1A2035"
              strokeWidth={1.5}
            />
          );
        })()}

        {/* X-axis ticks */}
        {xTicks.map((dt, i) => {
          const t = dt.getTime();
          const drawW = WIDTH - PADDING.left - PADDING.right;
          const x = PADDING.left + ((t - minDate) / (maxDate - minDate || 1)) * drawW;
          const label = dt.toLocaleDateString("en-US", { month: "short", day: "numeric" });
          return (
            <text key={i} x={x} y={HEIGHT - 4} textAnchor="middle" fontSize={8} fill="#64748B">
              {label}
            </text>
          );
        })}
      </svg>
    </div>
  );
}

export default HealthTrendLine;
