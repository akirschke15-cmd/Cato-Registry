import type { HealthColor } from "@/types/workstream";
import { HEALTH_DOT_CLASS, HEALTH_DOT_PULSE } from "@/lib/colors";

interface HealthDotProps {
  health: HealthColor;
  size?: "sm" | "md";
}

export default function HealthDot({ health, size = "sm" }: HealthDotProps) {
  const sizeClass = size === "md" ? "w-3 h-3" : "w-2.5 h-2.5";
  return (
    <span className={`relative flex-shrink-0 ${sizeClass}`}>
      {HEALTH_DOT_PULSE[health] && (
        <span
          className={`absolute inset-0 rounded-full animate-health-pulse ${HEALTH_DOT_CLASS[health]}`}
          aria-hidden="true"
        />
      )}
      <span className={`relative block ${sizeClass} rounded-full ${HEALTH_DOT_CLASS[health]}`} />
    </span>
  );
}
