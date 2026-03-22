import { useState, useEffect, useCallback } from "react";
import { apiClient } from "@/lib/api";
import type {
  Workstream,
  StatusEntry,
  Milestone,
  RiskFlag,
} from "@/types/workstream";

// ---------------------------------------------------------------------------
// Dev fallback data — mirrors the ws-001 Change Management workstream so
// all UI states are exercisable without a running backend.
// ---------------------------------------------------------------------------

const DEV_WORKSTREAM: Workstream = {
  id: "ws-001",
  name: "Change Management",
  description:
    "Organizational readiness and stakeholder engagement across Waypoint.",
  owner_id: "u-001",
  status: "active",
  phase: "Planning",
  start_date: "2026-01-06",
  target_completion_date: "2026-06-30",
  actual_completion_date: null,
  current_health: "green",
  created_at: "2026-01-06T08:00:00Z",
  updated_at: "2026-03-18T14:22:00Z",
};

const DEV_STATUS_ENTRIES: StatusEntry[] = [
  {
    id: "se-001",
    workstream_id: "ws-001",
    summary: "Completed stakeholder mapping and initial communication plan.",
    details: "All key stakeholders identified across 12 departments.",
    status_at: "2026-03-18T14:22:00Z",
    progress_percentage: 68,
    blockers: ["Exec sponsor availability for Week 12 workshop"],
    next_steps: [
      "Schedule sponsor alignment call",
      "Finalize training module draft",
    ],
    created_by_id: "u-001",
    created_at: "2026-03-18T14:22:00Z",
  },
  {
    id: "se-002",
    workstream_id: "ws-001",
    summary: "Kicked off change impact assessment.",
    details: null,
    status_at: "2026-03-04T10:00:00Z",
    progress_percentage: 45,
    blockers: [],
    next_steps: ["Complete impact assessment", "Begin communication drafts"],
    created_by_id: "u-001",
    created_at: "2026-03-04T10:00:00Z",
  },
];

const DEV_MILESTONES: Milestone[] = [
  {
    id: "ms-001",
    workstream_id: "ws-001",
    title: "Stakeholder Map Approved",
    description: "All stakeholders identified and signed off by leadership.",
    status: "complete",
    target_date: "2026-02-28",
    actual_completion_date: "2026-02-26",
    priority: "high",
    dependencies: [],
    created_at: "2026-01-10T08:00:00Z",
  },
  {
    id: "ms-002",
    workstream_id: "ws-001",
    title: "Training Module v1 Draft",
    description: "First draft of all training content for frontline staff.",
    status: "in_progress",
    target_date: "2026-04-15",
    actual_completion_date: null,
    priority: "critical",
    dependencies: ["ms-001"],
    created_at: "2026-01-10T08:00:00Z",
  },
  {
    id: "ms-003",
    workstream_id: "ws-001",
    title: "Pilot Group Readiness Sign-off",
    description: "Pilot department declares readiness for Waypoint go-live.",
    status: "planned",
    target_date: "2026-05-31",
    actual_completion_date: null,
    priority: "high",
    dependencies: ["ms-002"],
    created_at: "2026-01-10T08:00:00Z",
  },
  {
    id: "ms-004",
    workstream_id: "ws-001",
    title: "Legacy Process Sunset",
    description: "Old manual process officially retired.",
    status: "missed",
    target_date: "2026-03-01",
    actual_completion_date: null,
    priority: "medium",
    dependencies: [],
    created_at: "2026-01-10T08:00:00Z",
  },
];

const DEV_RISKS: RiskFlag[] = [
  {
    id: "rf-001",
    workstream_id: "ws-001",
    risk_type: "resource_gap",
    severity: "high",
    title: "Change lead bandwidth at 90% capacity",
    description:
      "Primary change lead is simultaneously supporting two other initiatives, creating delivery risk.",
    mitigation_plan:
      "Escalate to program manager to negotiate scope reduction or add a part-time resource.",
    is_active: true,
    detected_by: "manual",
    flagged_by_id: "u-001",
    resolved_at: null,
    created_at: "2026-03-15T09:00:00Z",
  },
  {
    id: "rf-002",
    workstream_id: "ws-001",
    risk_type: "schedule_delay",
    severity: "medium",
    title: "Exec sponsor calendar conflict in April",
    description:
      "Quarterly earnings period conflicts with planned approval workshop.",
    mitigation_plan: "Move workshop to early March or delegate to VP-level.",
    is_active: true,
    detected_by: "ai_detection",
    flagged_by_id: null,
    resolved_at: null,
    created_at: "2026-03-18T14:22:00Z",
  },
  {
    id: "rf-003",
    workstream_id: "ws-001",
    risk_type: "dependency_risk",
    severity: "low",
    title: "Platform API dependency not yet stable",
    description: "Training module depends on Platform API that is still in alpha.",
    mitigation_plan: null,
    is_active: false,
    detected_by: "manual",
    flagged_by_id: "u-001",
    resolved_at: "2026-03-10T08:00:00Z",
    created_at: "2026-02-20T08:00:00Z",
  },
];

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

interface UseWorkstreamDetailResult {
  workstream: Workstream | null;
  statusEntries: StatusEntry[];
  milestones: Milestone[];
  risks: RiskFlag[];
  loading: boolean;
  error: string | null;
  refetch: () => void;
}

export function useWorkstreamDetail(
  workstreamId: string
): UseWorkstreamDetailResult {
  const [workstream, setWorkstream] = useState<Workstream | null>(null);
  const [statusEntries, setStatusEntries] = useState<StatusEntry[]>([]);
  const [milestones, setMilestones] = useState<Milestone[]>([]);
  const [risks, setRisks] = useState<RiskFlag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const [wsRes, seRes, msRes, rfRes] = await Promise.all([
        apiClient.get<Workstream>(`/workstreams/${workstreamId}`),
        apiClient.get<StatusEntry[]>(
          `/workstreams/${workstreamId}/status-entries`
        ),
        apiClient.get<Milestone[]>(`/workstreams/${workstreamId}/milestones`),
        apiClient.get<RiskFlag[]>(`/workstreams/${workstreamId}/risks`),
      ]);

      setWorkstream(wsRes.data);
      setStatusEntries(seRes.data);
      setMilestones(msRes.data);
      setRisks(rfRes.data);
    } catch (err: unknown) {
      // In development fall back to representative seed data so the UI can be
      // built and tested without a running backend.
      if (import.meta.env.DEV) {
        const match =
          workstreamId === DEV_WORKSTREAM.id ? DEV_WORKSTREAM : null;
        setWorkstream(match ?? { ...DEV_WORKSTREAM, id: workstreamId });
        setStatusEntries(DEV_STATUS_ENTRIES);
        setMilestones(DEV_MILESTONES);
        setRisks(DEV_RISKS);
        setError(null);
      } else {
        const message =
          err instanceof Error
            ? err.message
            : "Failed to load workstream details.";
        setError(message);
        setWorkstream(null);
        setStatusEntries([]);
        setMilestones([]);
        setRisks([]);
      }
    } finally {
      setLoading(false);
    }
  }, [workstreamId]);

  useEffect(() => {
    void fetchAll();
  }, [fetchAll]);

  return {
    workstream,
    statusEntries,
    milestones,
    risks,
    loading,
    error,
    refetch: fetchAll,
  };
}
