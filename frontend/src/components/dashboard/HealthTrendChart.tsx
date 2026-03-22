import { useMemo, useState } from "react";
import type { HealthColor } from "@/types/workstream";
import { GLASS_CARD } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface HealthSnapshot {
  date: string;
  score: number;
  health: HealthColor;
}

export interface WorkstreamTrend {
  workstream_name: string;
  snapshots: HealthSnapshot[];
}

interface HealthTrendChartProps {
  trends: WorkstreamTrend[];
  days?: number;
}

// ---------------------------------------------------------------------------
// Mock data generator (used when backend snapshots are not yet available)
// ---------------------------------------------------------------------------

const WORKSTREAM_NAMES = [
  "Change Management",
  "Agent Design",
  "Governance Alignment",
  "AgentOps",
  "Platform",
];

// Starting scores that match the dev-fallback workstream states on DashboardPage.
const BASE_SCORES: Record<string, number> = {
  "Change Management": 0.82,
  "Agent Design": 0.61,
  "Governance Alignment": 0.38,
  "AgentOps": 0.78,
  "Platform": 0.80,
};

function _scoreToHealth(score: number): HealthColor {
  if (score >= 0.75) return "green";
  if (score >= 0.5) return "yellow";
  return "red";
}

export function generateMockTrends(days: number = 30): WorkstreamTrend[] {
  const today = new Date();
  return WORKSTREAM_NAMES.map((name) => {
    const base = BASE_SCORES[name] ?? 0.7;
    const snapshots: HealthSnapshot[] = [];

    for (let d = days - 1; d >= 0; d--) {
      const dt = new Date(today);
      dt.setDate(dt.getDate() - d);

      // Apply a small random walk bounded to [0.1, 1.0].
      const noise = (Math.random() - 0.5) * 0.06;
      // Governance trends downward over time; others trend slightly up.
      const drift = name === "Governance Alignment" ? -0.004 : 0.002;
      const prev = snapshots[snapshots.length - 1]?.score ?? base;
      const score = Math.min(1.0, Math.max(0.1, prev + noise + drift));

      snapshots.push({
        date: dt.toISOString().split("T")[0],
        score: Math.round(score * 1000) / 1000,
        health: _scoreToHealth(score),
      });
    }

    return { workstream_name: name, snapshots };
  });
}

// ---------------------------------------------------------------------------
// Color constants
// ---------------------------------------------------------------------------

const HEALTH_BAND_COLORS = {
  green: { fill: "#22C55E", bg: "rgba(34,197,94,0.04)" },
  yellow: { fill: "#FFBF00", bg: "rgba(255,191,0,0.04)" },
  red: { fill: "#C8102E", bg: "rgba(200,16,46,0.04)" },
};

// Line colors per workstream index — SWA-palette friendly
const LINE_COLORS = [
  "#4A6BD6", // swa-blue-light
  "#22C55E", // green
  "#FFBF00", // gold
  "#C8102E", // red
  "#818CF8", // indigo
];

// ---------------------------------------------------------------------------
// SVG chart helpers
// ---------------------------------------------------------------------------

const CHART_PADDING = { top: 16, right: 16, bottom: 36, left: 40 };
const CHART_HEIGHT = 220;

interface TooltipData {
  x: number;
  y: number;
  workstream_name: string;
  date: string;
  score: number;
  health: HealthColor;
}

// Build a smooth cubic bezier path through the snapshot points
function buildSmoothPath(
  snapshots: HealthSnapshot[],
  width: number,
  height: number,
  minDate: number,
  maxDate: number
): string {
  if (snapshots.length === 0) return "";

  const pts = snapshots.map((s) => {
    const t = new Date(s.date).getTime();
    const x =
      CHART_PADDING.left +
      ((t - minDate) / (maxDate - minDate || 1)) *
        (width - CHART_PADDING.left - CHART_PADDING.right);
    const y =
      CHART_PADDING.top +
      (1 - s.score) *
        (height - CHART_PADDING.top - CHART_PADDING.bottom);
    return { x, y };
  });

  if (pts.length === 1) {
    return `M${pts[0].x.toFixed(1)},${pts[0].y.toFixed(1)}`;
  }

  // Catmull-Rom to cubic bezier approximation for smooth curves
  let d = `M${pts[0].x.toFixed(1)},${pts[0].y.toFixed(1)}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)];
    const p1 = pts[i];
    const p2 = pts[i + 1];
    const p3 = pts[Math.min(pts.length - 1, i + 2)];

    const cp1x = p1.x + (p2.x - p0.x) / 6;
    const cp1y = p1.y + (p2.y - p0.y) / 6;
    const cp2x = p2.x - (p3.x - p1.x) / 6;
    const cp2y = p2.y - (p3.y - p1.y) / 6;

    d += ` C${cp1x.toFixed(1)},${cp1y.toFixed(1)} ${cp2x.toFixed(1)},${cp2y.toFixed(1)} ${p2.x.toFixed(1)},${p2.y.toFixed(1)}`;
  }
  return d;
}

// Build gradient fill area path (line path + close at bottom)
function buildAreaPath(
  snapshots: HealthSnapshot[],
  width: number,
  height: number,
  minDate: number,
  maxDate: number
): string {
  if (snapshots.length === 0) return "";
  const drawH = height - CHART_PADDING.top - CHART_PADDING.bottom;
  const bottomY = CHART_PADDING.top + drawH;

  const pts = snapshots.map((s) => {
    const t = new Date(s.date).getTime();
    const x =
      CHART_PADDING.left +
      ((t - minDate) / (maxDate - minDate || 1)) *
        (width - CHART_PADDING.left - CHART_PADDING.right);
    const y = CHART_PADDING.top + (1 - s.score) * drawH;
    return { x, y };
  });

  const linePart = buildSmoothPath(snapshots, width, height, minDate, maxDate);
  const lastPt = pts[pts.length - 1];
  const firstPt = pts[0];

  return `${linePart} L${lastPt.x.toFixed(1)},${bottomY.toFixed(1)} L${firstPt.x.toFixed(1)},${bottomY.toFixed(1)} Z`;
}

// ---------------------------------------------------------------------------
// HealthTrendChart component
// ---------------------------------------------------------------------------

function HealthTrendChart({ trends, days = 30 }: HealthTrendChartProps) {
  const effectiveTrends = useMemo(
    () => trends.length > 0 ? trends : generateMockTrends(days),
    [trends, days]
  );
  const [tooltip, setTooltip] = useState<TooltipData | null>(null);
  const [hiddenLines, setHiddenLines] = useState<Set<string>>(new Set());

  // Compute date range across all trends for a shared x-axis.
  const { minDate, maxDate } = useMemo(() => {
    const allDates = effectiveTrends.flatMap((t) =>
      t.snapshots.map((s) => new Date(s.date).getTime())
    );
    return {
      minDate: Math.min(...allDates),
      maxDate: Math.max(...allDates),
    };
  }, [effectiveTrends]);

  // X-axis tick labels: evenly spaced dates.
  const xTicks = useMemo(() => {
    const count = 5;
    return Array.from({ length: count }, (_, i) => {
      const t = minDate + (i / (count - 1)) * (maxDate - minDate);
      return new Date(t);
    });
  }, [minDate, maxDate]);

  // Y-axis ticks at 0, 0.25, 0.5, 0.75, 1.0.
  const yTicks = [0, 0.25, 0.5, 0.75, 1.0];

  const toggleLine = (name: string) => {
    setHiddenLines((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  const handleMouseMove = (
    e: React.MouseEvent<SVGSVGElement>,
    svgRef: SVGSVGElement | null
  ) => {
    if (svgRef == null) return;
    const rect = svgRef.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const width = rect.width;
    const height = rect.height;
    const drawW = width - CHART_PADDING.left - CHART_PADDING.right;
    const drawH = height - CHART_PADDING.top - CHART_PADDING.bottom;

    // Find the closest snapshot across all visible workstreams.
    let closest: TooltipData | null = null;
    let closestDx = Infinity;

    effectiveTrends.forEach((trend) => {
      if (hiddenLines.has(trend.workstream_name)) return;
      trend.snapshots.forEach((s) => {
        const t = new Date(s.date).getTime();
        const x =
          CHART_PADDING.left +
          ((t - minDate) / (maxDate - minDate || 1)) * drawW;
        const dx = Math.abs(x - mouseX);
        if (dx < closestDx) {
          closestDx = dx;
          const y = CHART_PADDING.top + (1 - s.score) * drawH;
          closest = { x, y, workstream_name: trend.workstream_name, ...s };
        }
      });
    });

    setTooltip(closest);
  };

  const [svgEl, setSvgEl] = useState<SVGSVGElement | null>(null);

  return (
    <div
      className={`${GLASS_CARD} p-5 animate-fade-in delay-400`}
      aria-label="Health trend chart"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-slate-200 tracking-tight">
          Health Trends
        </h3>
        <div className="flex items-center gap-3">
          <span className="text-[11px] text-slate-600 uppercase tracking-wider">Last {days} days</span>
          {trends.length === 0 && (
            <span className="text-[11px] text-slate-700 italic">sample data</span>
          )}
        </div>
      </div>

      {/* Legend — pill-shaped toggles */}
      <div className="flex flex-wrap gap-2 mb-4">
        {effectiveTrends.map((trend, idx) => {
          const color = LINE_COLORS[idx % LINE_COLORS.length];
          const isHidden = hiddenLines.has(trend.workstream_name);
          return (
            <button
              key={trend.workstream_name}
              type="button"
              onClick={() => toggleLine(trend.workstream_name)}
              className={[
                "flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium",
                "border transition-all duration-200",
                isHidden
                  ? "opacity-30 border-white/[0.06] text-slate-600"
                  : "border-white/[0.08] text-slate-400 hover:border-white/[0.14] hover:text-slate-300",
              ].join(" ")}
              aria-pressed={!isHidden}
              aria-label={`Toggle ${trend.workstream_name} trend line`}
            >
              <span
                className="inline-block w-4 h-0.5 rounded-full flex-shrink-0"
                style={{ background: color }}
              />
              <span>{trend.workstream_name}</span>
            </button>
          );
        })}
      </div>

      {/* SVG chart */}
      <div className="relative w-full overflow-x-auto">
        <svg
          ref={setSvgEl}
          viewBox={`0 0 600 ${CHART_HEIGHT}`}
          className="w-full"
          style={{ height: CHART_HEIGHT }}
          onMouseMove={(e) => handleMouseMove(e, svgEl)}
          onMouseLeave={() => setTooltip(null)}
          aria-hidden="true"
        >
          {/* Gradient defs for area fills */}
          <defs>
            {effectiveTrends.map((trend, idx) => {
              const color = LINE_COLORS[idx % LINE_COLORS.length];
              return (
                <linearGradient
                  key={`grad-${trend.workstream_name}`}
                  id={`area-grad-${idx}`}
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop offset="0%" stopColor={color} stopOpacity="0.12" />
                  <stop offset="100%" stopColor={color} stopOpacity="0" />
                </linearGradient>
              );
            })}
          </defs>

          {/* Background health bands — very subtle */}
          <rect
            x={CHART_PADDING.left}
            y={CHART_PADDING.top}
            width={600 - CHART_PADDING.left - CHART_PADDING.right}
            height={(CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom) * 0.25}
            fill={HEALTH_BAND_COLORS.green.bg}
          />
          <rect
            x={CHART_PADDING.left}
            y={CHART_PADDING.top + (CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom) * 0.25}
            width={600 - CHART_PADDING.left - CHART_PADDING.right}
            height={(CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom) * 0.25}
            fill={HEALTH_BAND_COLORS.yellow.bg}
          />
          <rect
            x={CHART_PADDING.left}
            y={CHART_PADDING.top + (CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom) * 0.5}
            width={600 - CHART_PADDING.left - CHART_PADDING.right}
            height={(CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom) * 0.5}
            fill={HEALTH_BAND_COLORS.red.bg}
          />

          {/* Y-axis gridlines — very faint dashed lines */}
          {yTicks.map((tick) => {
            const drawH = CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom;
            const y = CHART_PADDING.top + (1 - tick) * drawH;
            return (
              <g key={tick}>
                <line
                  x1={CHART_PADDING.left}
                  y1={y}
                  x2={600 - CHART_PADDING.right}
                  y2={y}
                  stroke="rgba(148,163,184,0.06)"
                  strokeWidth={1}
                  strokeDasharray="4 4"
                />
                <text
                  x={CHART_PADDING.left - 6}
                  y={y + 4}
                  textAnchor="end"
                  fontSize={8}
                  fontFamily="JetBrains Mono, monospace"
                  fill="rgba(100,116,139,0.7)"
                >
                  {tick.toFixed(2)}
                </text>
              </g>
            );
          })}

          {/* X-axis labels */}
          {xTicks.map((dt, i) => {
            const t = dt.getTime();
            const drawW = 600 - CHART_PADDING.left - CHART_PADDING.right;
            const x = CHART_PADDING.left + ((t - minDate) / (maxDate - minDate || 1)) * drawW;
            const label = dt.toLocaleDateString("en-US", { month: "short", day: "numeric" });
            return (
              <text
                key={i}
                x={x}
                y={CHART_HEIGHT - 8}
                textAnchor="middle"
                fontSize={8}
                fontFamily="JetBrains Mono, monospace"
                fill="rgba(100,116,139,0.7)"
              >
                {label}
              </text>
            );
          })}

          {/* Area fills (render before lines for correct z-order) */}
          {effectiveTrends.map((trend, idx) => {
            if (hiddenLines.has(trend.workstream_name)) return null;
            const areaPath = buildAreaPath(
              trend.snapshots,
              600,
              CHART_HEIGHT,
              minDate,
              maxDate
            );
            return (
              <path
                key={`area-${trend.workstream_name}`}
                d={areaPath}
                fill={`url(#area-grad-${idx})`}
              />
            );
          })}

          {/* Smooth trend lines */}
          {effectiveTrends.map((trend, idx) => {
            if (hiddenLines.has(trend.workstream_name)) return null;
            const color = LINE_COLORS[idx % LINE_COLORS.length];
            const linePath = buildSmoothPath(
              trend.snapshots,
              600,
              CHART_HEIGHT,
              minDate,
              maxDate
            );
            return (
              <path
                key={trend.workstream_name}
                d={linePath}
                fill="none"
                stroke={color}
                strokeWidth={1.5}
                strokeLinejoin="round"
                strokeLinecap="round"
                opacity={0.85}
              />
            );
          })}

          {/* Tooltip crosshair */}
          {tooltip != null && (
            <g>
              <line
                x1={tooltip.x}
                y1={CHART_PADDING.top}
                x2={tooltip.x}
                y2={CHART_HEIGHT - CHART_PADDING.bottom}
                stroke="rgba(148,163,184,0.2)"
                strokeWidth={1}
                strokeDasharray="3 2"
              />
              <circle
                cx={tooltip.x}
                cy={tooltip.y}
                r={3.5}
                fill={
                  tooltip.health === "green"
                    ? "#22C55E"
                    : tooltip.health === "yellow"
                      ? "#FFBF00"
                      : "#C8102E"
                }
                stroke="rgba(255,255,255,0.2)"
                strokeWidth={1.5}
              />
            </g>
          )}
        </svg>

        {/* Tooltip popup — glassmorphism */}
        {tooltip != null && (
          <div
            className="absolute pointer-events-none z-10 bg-slate-900/90 backdrop-blur-md rounded-lg border border-white/[0.08] shadow-[0_8px_24px_rgba(0,0,0,0.5)] px-3 py-2 text-xs"
            style={{
              left: Math.min(tooltip.x + 10, 480),
              top: Math.max(tooltip.y - 44, 4),
            }}
          >
            <p className="font-semibold text-slate-200 mb-1">{tooltip.workstream_name}</p>
            <p className="text-slate-600 font-mono">{tooltip.date}</p>
            <p className="text-slate-400 mt-0.5">
              Score: <span className="font-bold text-slate-300 font-mono">{tooltip.score.toFixed(3)}</span>
            </p>
            <p
              className={
                tooltip.health === "green"
                  ? "text-success text-[10px] uppercase tracking-wider font-semibold mt-0.5"
                  : tooltip.health === "yellow"
                    ? "text-warning text-[10px] uppercase tracking-wider font-semibold mt-0.5"
                    : "text-error text-[10px] uppercase tracking-wider font-semibold mt-0.5"
              }
            >
              {tooltip.health}
            </p>
          </div>
        )}
      </div>

      {/* Zone legend — compact */}
      <div className="mt-3 flex gap-4 text-[11px] text-slate-700">
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-2 h-2 rounded-sm bg-success/30" />
          Green ≥ 0.75
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-2 h-2 rounded-sm bg-warning/30" />
          Yellow 0.50–0.74
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block w-2 h-2 rounded-sm bg-error/30" />
          Red &lt; 0.50
        </span>
      </div>
    </div>
  );
}

export default HealthTrendChart;
