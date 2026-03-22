import type { Workstream } from "@/types/workstream";

interface HealthSummaryProps {
  workstreams: Workstream[];
}

interface HealthCardProps {
  count: number;
  label: string;
  glowClass: string;
  textClass: string;
  iconBgClass: string;
  bottomGradientClass: string;
  animationDelay: string;
  icon: React.ReactNode;
}

function HealthCard({
  count,
  label,
  glowClass,
  textClass,
  iconBgClass,
  bottomGradientClass,
  animationDelay,
  icon,
}: HealthCardProps) {
  return (
    <div
      className={[
        // Glassmorphism base
        "relative bg-slate-800/30 backdrop-blur-xl border border-white/[0.06] rounded-xl p-5",
        "flex items-center gap-4 overflow-hidden",
        // Entrance animation with stagger
        "animate-fade-in",
        animationDelay,
        // Hover lift
        "transition-all duration-300 hover:-translate-y-0.5 hover:border-white/[0.1]",
        "shadow-card hover:shadow-card-hover",
      ].join(" ")}
    >
      {/* Subtle full-card bottom glow matching health color */}
      <div
        className={`absolute bottom-0 left-0 right-0 h-24 ${bottomGradientClass} opacity-60 pointer-events-none`}
        aria-hidden="true"
      />

      {/* Icon circle */}
      <div
        className={`relative flex-shrink-0 w-10 h-10 rounded-full ${iconBgClass} flex items-center justify-center`}
        aria-hidden="true"
      >
        {icon}
      </div>

      {/* Stats */}
      <div className="relative">
        <p className={`text-4xl font-light ${textClass} tracking-tighter leading-none`}>
          {count}
        </p>
        <p className="text-xs text-slate-500 mt-1 font-medium uppercase tracking-wider">{label}</p>
      </div>

      {/* Subtle right-side glow accent */}
      <div
        className={`absolute -right-6 top-1/2 -translate-y-1/2 w-20 h-20 rounded-full ${glowClass} blur-2xl opacity-30 pointer-events-none`}
        aria-hidden="true"
      />
    </div>
  );
}

function HealthSummary({ workstreams }: HealthSummaryProps) {
  const greenCount = workstreams.filter((w) => w.current_health === "green").length;
  const yellowCount = workstreams.filter((w) => w.current_health === "yellow").length;
  const redCount = workstreams.filter((w) => w.current_health === "red").length;

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4" aria-label="Health summary">
      <HealthCard
        count={greenCount}
        label="On Track"
        glowClass="bg-success"
        textClass="text-success"
        iconBgClass="bg-success/10"
        bottomGradientClass="bg-gradient-to-t from-success/[0.07] to-transparent"
        animationDelay="delay-100"
        icon={
          <svg
            className="w-5 h-5 text-success"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        }
      />

      <HealthCard
        count={yellowCount}
        label="At Risk"
        glowClass="bg-warning"
        textClass="text-warning"
        iconBgClass="bg-warning/10"
        bottomGradientClass="bg-gradient-to-t from-warning/[0.07] to-transparent"
        animationDelay="delay-200"
        icon={
          <svg
            className="w-5 h-5 text-warning"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z"
            />
          </svg>
        }
      />

      <HealthCard
        count={redCount}
        label="Blocked"
        glowClass="bg-error"
        textClass="text-error"
        iconBgClass="bg-error/10"
        bottomGradientClass="bg-gradient-to-t from-error/[0.07] to-transparent"
        animationDelay="delay-300"
        icon={
          <svg
            className="w-5 h-5 text-error"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M6 18L18 6M6 6l12 12"
            />
          </svg>
        }
      />
    </div>
  );
}

export default HealthSummary;
