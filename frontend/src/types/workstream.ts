export type WorkstreamStatus = "active" | "at_risk" | "blocked" | "complete";
export type HealthColor = "green" | "yellow" | "red";
export type MilestoneStatus = "planned" | "in_progress" | "complete" | "missed";
export type Priority = "critical" | "high" | "medium" | "low";
export type RiskType =
  | "schedule_delay"
  | "resource_gap"
  | "technical_blocker"
  | "dependency_risk"
  | "other";
export type Severity = "critical" | "high" | "medium" | "low";
export type UserRole = "admin" | "lead" | "viewer";

export interface Workstream {
  id: string;
  name: string;
  description: string | null;
  owner_id: string | null;
  status: WorkstreamStatus;
  phase: string | null;
  start_date: string | null;
  target_completion_date: string | null;
  actual_completion_date: string | null;
  current_health: HealthColor;
  created_at: string;
  updated_at: string;
}

export interface StatusEntry {
  id: string;
  workstream_id: string;
  summary: string;
  details: string | null;
  status_at: string | null;
  progress_percentage: number;
  blockers: string[];
  next_steps: string[];
  created_by_id: string | null;
  created_at: string;
}

export interface Milestone {
  id: string;
  workstream_id: string;
  title: string;
  description: string | null;
  status: MilestoneStatus;
  target_date: string | null;
  actual_completion_date: string | null;
  priority: Priority;
  dependencies: string[];
  created_at: string;
}

export interface RiskFlag {
  id: string;
  workstream_id: string;
  risk_type: RiskType;
  severity: Severity;
  title: string;
  description: string | null;
  mitigation_plan: string | null;
  is_active: boolean;
  detected_by: "manual" | "ai_detection";
  flagged_by_id: string | null;
  resolved_at: string | null;
  created_at: string;
}
