import { cn } from "@/lib/utils";

export type TabId =
  | "overview"
  | "milestones"
  | "risks"
  | "status-history"
  | "ai-insights";

interface Tab {
  id: TabId;
  label: string;
}

const TABS: Tab[] = [
  { id: "overview", label: "Overview" },
  { id: "milestones", label: "Milestones" },
  { id: "risks", label: "Risks" },
  { id: "status-history", label: "Status History" },
  { id: "ai-insights", label: "AI Insights" },
];

interface WorkstreamTabsProps {
  activeTab: TabId;
  onChange: (tab: TabId) => void;
}

function WorkstreamTabs({ activeTab, onChange }: WorkstreamTabsProps) {
  return (
    <nav
      role="tablist"
      aria-label="Workstream sections"
      className="flex gap-1 border-b border-navy-lighter overflow-x-auto"
    >
      {TABS.map((tab) => {
        const isActive = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            role="tab"
            aria-selected={isActive}
            aria-controls={`tabpanel-${tab.id}`}
            id={`tab-${tab.id}`}
            type="button"
            onClick={() => onChange(tab.id)}
            className={cn(
              "px-4 py-3 text-sm font-medium whitespace-nowrap transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-swa-blue",
              isActive
                ? "text-swa-blue-light border-b-2 border-swa-blue"
                : "text-slate-400 hover:text-slate-200 border-b-2 border-transparent"
            )}
          >
            {tab.label}
          </button>
        );
      })}
    </nav>
  );
}

export default WorkstreamTabs;
