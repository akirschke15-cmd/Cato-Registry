export type AssetType =
  | "skill"
  | "subagent"
  | "mcp"
  | "slash"
  | "hook"
  | "plugin"
  | "script"
  | "library"
  | "webapp"
  | "prompt"
  | "workflow"
  | "dataset";

export type Category = "claude_code" | "internal_tool";

export interface TypeDef {
  label: string;
  mono: string;
  cat: Category;
  accent: string;
}

export interface CategoryDef {
  label: string;
  desc: string;
}

export interface Author {
  handle: string;
  name: string;
  role: string;
  av: string;
  color: string;
}

export interface PromptVariable {
  name: string;
  default: string;
  hint: string;
}

export interface CmdSpec {
  cmd: string;
  note?: string;
}

export interface ManualSpec {
  path: string;
  steps: string[];
}

export interface Install {
  cli?: CmdSpec;
  manual?: ManualSpec;
  mcp_json?: string;
  local?: CmdSpec;
  pip?: CmdSpec;
  source?: CmdSpec;
  prompt_template?: string;
  variables?: PromptVariable[];
  url?: string;
  pdf?: string;
}

export interface Asset {
  slug: string;
  name: string;
  title: string;
  summary: string;
  type: AssetType;
  category: Category;
  tags: string[];
  author: Author;
  version: string;
  license: string;
  language: string[];
  github: string | null;
  size: string;
  installs30: number;
  installsAll: number;
  updated: string;
  updated_iso: string;
  featured?: boolean;
  sparkline: number[];
  install: Install;
  readme: string;
  related: string[];
}

export interface TagCount {
  tag: string;
  count: number;
}

// ---------------------------------------------------------------------------
// Backend wire types — match the JSON returned by FastAPI (by_alias=True).
// These coexist with the legacy Asset type (used by registry.ts) until B11.
// ---------------------------------------------------------------------------

export interface BackendAuthor {
  handle: string;
  /** display_name aliased to "name" by Pydantic */
  name: string;
  role: string;
  av: string;
  color: string;
}

/** Shape returned by GET /assets (AssetSummaryOut with by_alias). */
export interface BackendAssetSummary {
  slug: string;
  name: string;
  title: string;
  summary: string;
  ai_summary: string | null;
  category: Category;
  type: AssetType;
  tags: string[];
  author: BackendAuthor;
  version: string;
  github: string | null;
  featured: boolean;
  /** installs_30d aliased to "installs30" */
  installs30: number;
  updated_at: string; // ISO 8601 datetime
  sparkline: number[];
}

/** Shape returned by GET /assets/{slug} (AssetOut with by_alias). */
export interface BackendAsset extends BackendAssetSummary {
  id: string;
  /** description_markdown aliased to "readme" */
  readme: string;
  license: string;
  language: string[];
  size: string;
  /** installs_all aliased to "installsAll" */
  installsAll: number;
  install: Record<string, unknown>;
  source: string;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}
