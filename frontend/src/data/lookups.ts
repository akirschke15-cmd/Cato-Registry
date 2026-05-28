import type { AssetType, Category, CategoryDef, TypeDef } from "./types";

export const TYPES: Record<AssetType, TypeDef> = {
  // Claude Code
  skill: { label: "Skill", mono: "SK", cat: "claude_code", accent: "var(--t-skill)" },
  subagent: { label: "Subagent", mono: "SA", cat: "claude_code", accent: "var(--t-subagent)" },
  mcp: { label: "MCP Server", mono: "MCP", cat: "claude_code", accent: "var(--t-mcp)" },
  slash: { label: "Slash Command", mono: "/", cat: "claude_code", accent: "var(--t-slash)" },
  hook: { label: "Hook", mono: "HK", cat: "claude_code", accent: "var(--t-hook)" },
  plugin: { label: "Plugin", mono: "PL", cat: "claude_code", accent: "var(--t-plugin)" },
  // Internal tools
  script: { label: "Script", mono: "SC", cat: "internal_tool", accent: "var(--t-script)" },
  library: { label: "Library", mono: "LB", cat: "internal_tool", accent: "var(--t-library)" },
  webapp: { label: "Web App", mono: "WA", cat: "internal_tool", accent: "var(--t-webapp)" },
  prompt: { label: "Prompt", mono: "PT", cat: "internal_tool", accent: "var(--t-prompt)" },
  workflow: { label: "Workflow", mono: "WF", cat: "internal_tool", accent: "var(--t-workflow)" },
  dataset: { label: "Dataset", mono: "DS", cat: "internal_tool", accent: "var(--t-dataset)" },
};

export const CATEGORIES: Record<Category, CategoryDef> = {
  claude_code: {
    label: "Claude Code asset",
    desc: "Skills, agents, MCP servers, hooks, slash commands, and plugins that extend Claude Code.",
  },
  internal_tool: {
    label: "Internal tool",
    desc: "Scripts, libraries, web apps, prompt templates, workflows, and datasets used inside the institute.",
  },
};
