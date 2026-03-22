import { useState, useEffect, useCallback } from "react";
import { apiClient } from "@/lib/api";
import type { Workstream } from "@/types/workstream";

// Dev fallback: representative data for local development when the API is
// unavailable. Covers all three health states so UI components are exercised.
const DEV_FALLBACK_WORKSTREAMS: Workstream[] = [
  {
    id: "ws-001",
    name: "Change Management",
    description: "Organizational readiness and stakeholder engagement across Waypoint.",
    owner_id: "u-001",
    status: "active",
    phase: "Planning",
    start_date: "2026-01-06",
    target_completion_date: "2026-06-30",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-01-06T08:00:00Z",
    updated_at: "2026-03-18T14:22:00Z",
  },
  {
    id: "ws-002",
    name: "Agent Design",
    description: "Design and specification of Waypoint AI agents and interaction patterns.",
    owner_id: "u-002",
    status: "at_risk",
    phase: "Design",
    start_date: "2026-01-13",
    target_completion_date: "2026-07-15",
    actual_completion_date: null,
    current_health: "yellow",
    created_at: "2026-01-13T08:00:00Z",
    updated_at: "2026-03-20T09:05:00Z",
  },
  {
    id: "ws-003",
    name: "Governance Alignment",
    description: "Policy, compliance, and governance framework for Waypoint deployment.",
    owner_id: "u-003",
    status: "blocked",
    phase: "Review",
    start_date: "2026-01-20",
    target_completion_date: "2026-05-31",
    actual_completion_date: null,
    current_health: "red",
    created_at: "2026-01-20T08:00:00Z",
    updated_at: "2026-03-21T16:45:00Z",
  },
  {
    id: "ws-004",
    name: "AgentOps",
    description: "Operational readiness, monitoring, and support for deployed agents.",
    owner_id: "u-004",
    status: "active",
    phase: "Implementation",
    start_date: "2026-02-03",
    target_completion_date: "2026-08-31",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-02-03T08:00:00Z",
    updated_at: "2026-03-19T11:30:00Z",
  },
  {
    id: "ws-005",
    name: "Platform",
    description: "Core infrastructure and platform capabilities powering Waypoint agents.",
    owner_id: "u-005",
    status: "active",
    phase: "Implementation",
    start_date: "2026-01-06",
    target_completion_date: "2026-09-30",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-01-06T08:00:00Z",
    updated_at: "2026-03-22T08:00:00Z",
  },
];

interface UseWorkstreamsResult {
  workstreams: Workstream[];
  loading: boolean;
  error: string | null;
  refetch: () => void;
}

export function useWorkstreams(): UseWorkstreamsResult {
  const [workstreams, setWorkstreams] = useState<Workstream[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchWorkstreams = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await apiClient.get<Workstream[]>("/workstreams");
      setWorkstreams(response.data);
    } catch (err: unknown) {
      // API not yet available in dev — fall back to representative seed data
      // so UI development can proceed independently.
      if (import.meta.env.DEV) {
        setWorkstreams(DEV_FALLBACK_WORKSTREAMS);
        setError(null);
      } else {
        const message =
          err instanceof Error ? err.message : "Failed to load workstreams.";
        setError(message);
        setWorkstreams([]);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchWorkstreams();
  }, [fetchWorkstreams]);

  return { workstreams, loading, error, refetch: fetchWorkstreams };
}
