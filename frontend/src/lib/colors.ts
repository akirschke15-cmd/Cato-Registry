import type { HealthColor, WorkstreamStatus } from "@/types/workstream";

export const HEALTH_COLORS: Record<HealthColor, string> = {
  green: "#22C55E",
  yellow: "#FFBF00",
  red: "#C8102E",
};

export const SEVERITY_COLORS: Record<string, string> = {
  critical: "#C8102E",
  high: "#F97316",
  medium: "#FFBF00",
  low: "#22C55E",
};

export function getHealthBgClass(health: HealthColor): string {
  const map: Record<HealthColor, string> = {
    green: "bg-success/20 text-success",
    yellow: "bg-warning/20 text-warning",
    red: "bg-error/20 text-error",
  };
  return map[health];
}

export const HEALTH_DOT_CLASS: Record<HealthColor, string> = {
  green: "bg-success",
  yellow: "bg-warning",
  red: "bg-error",
};

export const HEALTH_LABEL: Record<HealthColor, string> = {
  green: "On Track",
  yellow: "At Risk",
  red: "Blocked",
};

export const HEALTH_DOT_PULSE: Record<HealthColor, boolean> = {
  green: false,
  yellow: true,
  red: true,
};

export const STATUS_VARIANT: Record<WorkstreamStatus, "default" | "success" | "warning" | "error" | "info"> = {
  active: "info",
  at_risk: "warning",
  blocked: "error",
  complete: "success",
};

export const STATUS_LABEL: Record<WorkstreamStatus, string> = {
  active: "Active",
  at_risk: "At Risk",
  blocked: "Blocked",
  complete: "Complete",
};
