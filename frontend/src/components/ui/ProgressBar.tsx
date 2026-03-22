import { cn } from "@/lib/utils";

interface ProgressBarProps {
  value: number;
  /** Override the auto-computed color class (e.g. for theming). */
  colorClass?: string;
  className?: string;
  label?: string;
}

/** Returns Tailwind bg color + glow shadow class based on the 0-100 value. */
function getColorClass(value: number): string {
  if (value > 66) return "bg-success shadow-[0_0_6px_rgba(34,197,94,0.4)]";
  if (value >= 33) return "bg-warning shadow-[0_0_6px_rgba(255,191,0,0.4)]";
  return "bg-error shadow-[0_0_6px_rgba(200,16,46,0.4)]";
}

function ProgressBar({ value, colorClass, className, label }: ProgressBarProps) {
  const clamped = Math.min(100, Math.max(0, value));
  const resolvedColor = colorClass ?? getColorClass(clamped);

  return (
    <div
      role="progressbar"
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label ?? `Progress: ${clamped}%`}
      className={cn("h-1.5 w-full bg-white/[0.06] rounded-full overflow-hidden", className)}
    >
      <div
        className={cn(
          "h-full rounded-full transition-all duration-700 ease-out",
          resolvedColor
        )}
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}

export default ProgressBar;
