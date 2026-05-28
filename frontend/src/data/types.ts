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
