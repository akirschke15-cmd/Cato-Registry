import type { UserRole } from "./workstream";

export interface User {
  id: string;
  sso_id: string;
  email: string;
  name: string;
  role: UserRole;
  assigned_workstreams: string[];
  is_active: boolean;
}
