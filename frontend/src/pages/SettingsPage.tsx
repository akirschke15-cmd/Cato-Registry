import Badge from "@/components/ui/Badge";
import { GLASS_CARD } from "@/lib/utils";

function SettingsPage() {
  return (
    <div className="space-y-5 animate-fade-in">
      {/* Notification settings card */}
      <div className={`${GLASS_CARD} p-6`}>
        <h2 className="text-sm font-semibold text-slate-200 tracking-tight mb-5">
          Notification Settings
        </h2>
        <div className="space-y-1">
          <SettingRow
            label="Email Alerts"
            description="Send email notifications for critical risks and overdue milestones"
            enabled={false}
          />
          <SettingRow
            label="Slack Alerts"
            description="Post notifications to Slack for critical events"
            enabled={false}
          />
          <SettingRow
            label="AI Summarization"
            description="Enable Claude-powered executive summaries and risk detection"
            enabled={true}
          />
          <SettingRow
            label="Risk Detection"
            description="Automatically detect schedule, blocker, and milestone risks"
            enabled={true}
          />
        </div>
      </div>

      {/* System information card */}
      <div className={`${GLASS_CARD} p-6`}>
        <h2 className="text-sm font-semibold text-slate-200 tracking-tight mb-5">
          System Information
        </h2>
        <div className="grid grid-cols-2 gap-5 text-sm">
          <InfoRow label="Version" value="0.1.0" />
          <div>
            <span className="text-[11px] text-slate-600 uppercase tracking-widest">Environment</span>
            <div className="mt-1.5">
              <Badge variant="info" size="sm">Development</Badge>
            </div>
          </div>
          <InfoRow label="AI Model" value="Claude 3.5 Sonnet" />
          <InfoRow label="Database" value="PostgreSQL 15" />
        </div>
      </div>
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <span className="text-[11px] text-slate-600 uppercase tracking-widest">{label}</span>
      <p className="text-slate-300 mt-1 text-sm">{value}</p>
    </div>
  );
}

function SettingRow({
  label,
  description,
  enabled,
}: {
  label: string;
  description: string;
  enabled: boolean;
}) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-white/[0.04] last:border-0">
      <div>
        <p className="text-slate-300 text-sm font-medium">{label}</p>
        <p className="text-slate-600 text-xs mt-0.5 leading-relaxed">{description}</p>
      </div>
      <div className="flex-shrink-0 ml-6 flex items-center gap-2">
        {/* Toggle dot indicator */}
        <span
          className={`w-1.5 h-1.5 rounded-full ${enabled ? "bg-success" : "bg-slate-700"} ${enabled ? "shadow-[0_0_6px_rgba(34,197,94,0.6)]" : ""}`}
          aria-hidden="true"
        />
        <Badge variant={enabled ? "success" : "default"} size="sm">
          {enabled ? "Enabled" : "Disabled"}
        </Badge>
      </div>
    </div>
  );
}

export default SettingsPage;
