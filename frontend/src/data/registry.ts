import type {
  Asset,
  AssetType,
  Author,
  Category,
  CategoryDef,
  TagCount,
  TypeDef,
} from "./types";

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

export const AUTHORS: Record<string, Author> = {
  sgreene: { handle: "sgreene", name: "Sarah Greene", role: "Senior Policy Analyst", av: "SG", color: "oklch(0.55 0.13 30)" },
  mtorres: { handle: "mtorres", name: "Mike Torres", role: "Research Engineer", av: "MT", color: "oklch(0.50 0.10 240)" },
  jpark: { handle: "jpark", name: "Jenny Park", role: "Comms Director", av: "JP", color: "oklch(0.55 0.11 50)" },
  rkhan: { handle: "rkhan", name: "Rashid Khan", role: "Data Scientist", av: "RK", color: "oklch(0.48 0.09 200)" },
  ewolfe: { handle: "ewolfe", name: "Elena Wolfe", role: "AI Engineer", av: "EW", color: "oklch(0.45 0.08 60)" },
  dchen: { handle: "dchen", name: "David Chen", role: "Junior Fellow", av: "DC", color: "oklch(0.52 0.10 140)" },
  pmehta: { handle: "pmehta", name: "Priya Mehta", role: "Senior Fellow, Economics", av: "PM", color: "oklch(0.50 0.09 320)" },
  arutland: { handle: "arutland", name: "Alex Rutland", role: "Sr. Director, Applied AI", av: "AR", color: "oklch(0.45 0.08 30)" },
  llindgren: { handle: "llindgren", name: "Linnea Lindgren", role: "Editorial Lead", av: "LL", color: "oklch(0.50 0.07 100)" },
  jhayashi: { handle: "jhayashi", name: "Jun Hayashi", role: "Comms Engineer", av: "JH", color: "oklch(0.48 0.11 200)" },
};

const A = AUTHORS;

export const ASSETS: Asset[] = [
  {
    slug: "policy-brief-drafter",
    name: "policy-brief-drafter",
    title: "Policy Brief Drafter",
    summary:
      "Drafts a 1,200-word policy brief from a research question and 3–8 source links, with house-style citations and an executive summary.",
    type: "skill",
    category: "claude_code",
    tags: ["writing", "policy", "research", "drafting"],
    author: A.sgreene,
    version: "2.4.0",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/policy-brief-drafter",
    size: "1 file · 12 KB",
    installs30: 217,
    installsAll: 1842,
    updated: "4 days ago",
    updated_iso: "2026-05-23",
    featured: true,
    sparkline: [3, 5, 4, 8, 11, 9, 14, 18, 21, 26, 24, 32],
    install: {
      cli: {
        cmd: "claude plugin install cato-org/policy-brief-drafter",
        note: "Installs the skill globally into your Claude Code config.",
      },
      manual: {
        path: ".claude/skills/policy-brief-drafter.md",
        steps: [
          "Download policy-brief-drafter.md from the repo.",
          "Place the file in your project's .claude/skills/ directory.",
          "Restart Claude Code, or run /reload-skills.",
          "Invoke the skill by name from any Claude Code session.",
        ],
      },
    },
    readme: `# Policy Brief Drafter

A Claude Code **skill** that produces a CATO house-style policy brief from a research question and a small set of source documents.

## When to use

Call this skill when you have:
- A clearly framed research question
- 3–8 source links or files (PDFs, URLs, datasets)
- 5–15 minutes to review a draft

## What it produces

A ~1,200-word brief with:
1. Executive summary (3 bullets)
2. Background (1–2 paragraphs)
3. Findings (3–5 with inline citations)
4. Policy implications
5. Citations in CATO style

## Example

> Use the policy-brief-drafter skill to draft a brief on
> the labor-market effects of remote work, citing the
> attached BLS and OECD reports.

## Configuration

Front-matter options in the skill file let you adjust:

\`\`\`yaml
---
length: short | standard | long   # default: standard
audience: lay | technical | press # default: lay
style: cato_house | journal       # default: cato_house
---
\`\`\`

## Known limitations

- Doesn't fact-check sources — pair with \`fact-checker-agent\`
- Citation formatting assumes CATO style guide v3.1
- Will refuse if fewer than 3 sources are supplied`,
    related: ["fact-checker-agent", "cato-citation-formatter", "press-release-drafter"],
  },
  {
    slug: "fact-checker-agent",
    name: "fact-checker-agent",
    title: "Fact-Checker Agent",
    summary:
      'Subagent that audits a draft for unsupported claims, returning a per-claim verdict with source links or "no evidence found".',
    type: "subagent",
    category: "claude_code",
    tags: ["research", "editorial", "verification"],
    author: A.mtorres,
    version: "1.1.3",
    license: "Apache-2.0",
    language: ["Markdown"],
    github: "cato-org/fact-checker-agent",
    size: "1 file · 8 KB",
    installs30: 184,
    installsAll: 1203,
    updated: "1 week ago",
    updated_iso: "2026-05-20",
    featured: true,
    sparkline: [2, 4, 3, 6, 7, 11, 9, 14, 12, 18, 22, 19],
    install: {
      cli: { cmd: "claude plugin install cato-org/fact-checker-agent" },
      manual: {
        path: ".claude/agents/fact-checker.md",
        steps: [
          "Save fact-checker.md to .claude/agents/ in your project.",
          "Reference it in subagent calls or via the /agent command.",
        ],
      },
    },
    readme: `# Fact-Checker Agent

A specialized subagent that audits a draft document for unsupported factual claims.

## How it works

The agent reads your draft, extracts each substantive factual claim, and for each one:
1. Searches the provided source set (and the web if configured)
2. Assigns a verdict: \`supported\` / \`partially-supported\` / \`unsupported\` / \`contradicted\`
3. Cites the supporting passage or notes "no evidence found"

## Usage

\`\`\`
/agent fact-checker --draft ./draft.md --sources ./sources/
\`\`\`

## Output format

Returns a markdown report with one section per claim, plus a summary table of verdict counts. Pair with \`policy-brief-drafter\` for a draft→audit loop.

## Tuning

- \`--strictness=loose|normal|strict\` — controls what counts as a "claim"
- \`--web=on|off\` — whether to allow web fallback when local sources don't cover a claim`,
    related: ["policy-brief-drafter", "cato-citation-formatter"],
  },
  {
    slug: "cato-style-mcp",
    name: "cato-style-mcp",
    title: "CATO Style Guide MCP",
    summary:
      "Exposes the CATO editorial style guide as MCP tools: style lookups, term checks, and full doc validation against the house rules.",
    type: "mcp",
    category: "claude_code",
    tags: ["editorial", "style-guide", "comms"],
    author: A.llindgren,
    version: "0.9.2",
    license: "MIT",
    language: ["TypeScript"],
    github: "cato-org/cato-style-mcp",
    size: "14 files · 86 KB",
    installs30: 94,
    installsAll: 412,
    updated: "2 weeks ago",
    updated_iso: "2026-05-13",
    sparkline: [1, 2, 4, 3, 5, 7, 6, 9, 11, 8, 14, 12],
    install: {
      mcp_json: `{
  "mcpServers": {
    "cato-style": {
      "command": "npx",
      "args": ["-y", "@cato/style-mcp"],
      "env": { "CATO_STYLE_VERSION": "3.1" }
    }
  }
}`,
      local: { cmd: "npm install -g @cato/style-mcp" },
    },
    readme: `# CATO Style Guide MCP

An MCP server that exposes the institute's editorial style guide as callable tools.

## Tools exposed

- \`style.lookup(term)\` — returns the house entry for a term ("acceptable" / "avoid" / "context")
- \`style.check(text)\` — scans a passage and returns a list of flagged spans
- \`style.full_doc(markdown)\` — validates an entire doc, returns a report

## Use cases

- Inside a drafting flow: validate-as-you-write
- Inside the publishing pipeline: hard-fail on critical violations
- Inside review: produce a reviewer-friendly diff`,
    related: ["policy-brief-drafter", "press-release-drafter"],
  },
  {
    slug: "cato-citation-formatter",
    name: "cato-citation-formatter",
    title: "Citation Formatter (CATO style)",
    summary:
      "Skill that reformats a list of references into CATO's house citation style — handles books, journal articles, gov reports, and web sources.",
    type: "skill",
    category: "claude_code",
    tags: ["editorial", "citations", "writing"],
    author: A.llindgren,
    version: "1.2.0",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/citation-formatter",
    size: "1 file · 6 KB",
    installs30: 142,
    installsAll: 988,
    updated: "5 days ago",
    updated_iso: "2026-05-22",
    sparkline: [2, 3, 5, 4, 7, 6, 9, 8, 11, 13, 16, 14],
    install: {
      cli: { cmd: "claude plugin install cato-org/citation-formatter" },
      manual: {
        path: ".claude/skills/citation-formatter.md",
        steps: ["Download the skill file.", "Place in .claude/skills/.", "Invoke by name."],
      },
    },
    readme: `# CATO Citation Formatter

Pasted a bibliography? Get it in CATO house style.

## Supports

- Books, edited volumes, chapters
- Journal articles (incl. preprints)
- Government reports & legislation
- Web sources & datasets
- Mixed lists`,
    related: ["policy-brief-drafter", "cato-style-mcp"],
  },
  {
    slug: "campaign-finance-explorer",
    name: "campaign-finance-explorer",
    title: "Campaign Finance Explorer",
    summary:
      "Small internal web app for exploring FEC filings — filter by committee, candidate, cycle; surfaces unusual donation patterns.",
    type: "webapp",
    category: "internal_tool",
    tags: ["campaign-finance", "data", "fec"],
    author: A.rkhan,
    version: "2.0.1",
    license: "Internal",
    language: ["Python", "TypeScript"],
    github: "cato-org/campaign-finance-explorer",
    size: "210 files · 1.4 MB",
    installs30: 67,
    installsAll: 540,
    updated: "3 days ago",
    updated_iso: "2026-05-24",
    featured: true,
    sparkline: [4, 6, 5, 8, 7, 11, 9, 12, 14, 18, 20, 17],
    install: {
      url: "https://tools.cato.internal/campaign-finance",
      source: { cmd: "git clone https://github.com/cato-org/campaign-finance-explorer" },
    },
    readme: `# Campaign Finance Explorer

A small internal app for exploring FEC filings.

## Features

- Filter by committee, candidate, cycle, geography
- Donation-pattern anomaly detection (z-score against committee baseline)
- Export to CSV / Parquet
- Saved views

## Hosting

Internal-only. Auth via CATO SSO. See ops handbook for VPN requirements.`,
    related: ["fec-filing-parser", "donor-cluster-script"],
  },
  {
    slug: "fec-filing-parser",
    name: "fec-filing-parser",
    title: "FEC Filing Parser",
    summary:
      "Python library that parses FEC Form 3 / 3X / 3P filings into typed Python objects. Handles all amendments since 2002.",
    type: "library",
    category: "internal_tool",
    tags: ["campaign-finance", "fec", "data", "python"],
    author: A.rkhan,
    version: "3.2.1",
    license: "BSD-3-Clause",
    language: ["Python"],
    github: "cato-org/fec-filing-parser",
    size: "32 files · 220 KB",
    installs30: 38,
    installsAll: 401,
    updated: "3 weeks ago",
    updated_iso: "2026-05-06",
    sparkline: [1, 2, 3, 2, 4, 5, 4, 6, 5, 7, 8, 6],
    install: {
      pip: { cmd: "pip install cato-fec-parser" },
      source: { cmd: "git clone https://github.com/cato-org/fec-filing-parser" },
    },
    readme: `# FEC Filing Parser

Type-safe Python parser for FEC Forms 3 / 3X / 3P.

## Install

\`\`\`bash
pip install cato-fec-parser
\`\`\`

## Quick start

\`\`\`python
from cato_fec import parse_filing

f = parse_filing("forms/12345.txt")
print(f.committee_name)
for tx in f.transactions:
    if tx.amount > 5000:
        print(tx)
\`\`\``,
    related: ["campaign-finance-explorer"],
  },
  {
    slug: "press-release-drafter",
    name: "press-release-drafter",
    title: "Press Release Drafter",
    summary:
      "Skill for drafting a press release from a research finding — produces headline, lede, body, quotes, and boilerplate ready for the comms team.",
    type: "skill",
    category: "claude_code",
    tags: ["comms", "writing", "press"],
    author: A.jpark,
    version: "1.0.4",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/press-release-drafter",
    size: "1 file · 9 KB",
    installs30: 71,
    installsAll: 312,
    updated: "6 days ago",
    updated_iso: "2026-05-21",
    sparkline: [1, 2, 2, 4, 3, 5, 6, 5, 8, 7, 10, 9],
    install: {
      cli: { cmd: "claude plugin install cato-org/press-release-drafter" },
      manual: {
        path: ".claude/skills/press-release.md",
        steps: [
          "Download the skill.",
          "Place in .claude/skills/.",
          "Invoke by name with your finding as the prompt.",
        ],
      },
    },
    readme: `# Press Release Drafter

Produces a CATO-style press release in five sections: headline, dateline, lede, body, boilerplate.

## Inputs needed

- The research finding (1–3 sentences)
- The lead author and their title
- An optional quote to include verbatim
- The intended publication date

## Output

Markdown formatted for the comms team's intake form. Pairs well with \`cato-style-mcp\` for inline validation.`,
    related: ["policy-brief-drafter", "cato-style-mcp"],
  },
  {
    slug: "session-start-context",
    name: "session-start-context",
    title: "Session-Start Context Loader",
    summary:
      "Hook that fires at session start, injecting the current research project's context file and recent meeting notes into Claude's context.",
    type: "hook",
    category: "claude_code",
    tags: ["workflow", "context", "automation"],
    author: A.ewolfe,
    version: "0.4.0",
    license: "MIT",
    language: ["TypeScript"],
    github: "cato-org/session-start-context",
    size: "4 files · 18 KB",
    installs30: 52,
    installsAll: 198,
    updated: "2 weeks ago",
    updated_iso: "2026-05-14",
    sparkline: [1, 1, 2, 3, 2, 4, 3, 5, 6, 5, 7, 8],
    install: {
      cli: { cmd: "claude plugin install cato-org/session-start-context" },
      manual: {
        path: ".claude/hooks/session-start.ts",
        steps: [
          "Copy session-start.ts into .claude/hooks/.",
          "Configure CATO_PROJECT_ROOT in your env.",
          "Restart Claude Code.",
        ],
      },
    },
    readme: `# Session-Start Context Loader

A Claude Code hook that fires on \`session.start\` and:

1. Detects the current research project from cwd
2. Loads \`project.cato.md\` if present
3. Pulls the last 3 meeting-note files from the project's \`/notes\` directory
4. Injects all of the above as system context

Saves the manual "let me catch you up" preamble at the start of every session.`,
    related: ["research-project-init", "note-syncer"],
  },
  {
    slug: "brief-command",
    name: "/brief",
    title: "/brief slash command",
    summary:
      "Slash command that turns the current selection into a 3-bullet executive summary in CATO voice. Fast.",
    type: "slash",
    category: "claude_code",
    tags: ["comms", "summarize", "writing"],
    author: A.jpark,
    version: "1.0.0",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/brief-command",
    size: "1 file · 3 KB",
    installs30: 124,
    installsAll: 712,
    updated: "1 week ago",
    updated_iso: "2026-05-19",
    sparkline: [3, 4, 6, 5, 7, 8, 6, 11, 13, 10, 16, 14],
    install: {
      cli: { cmd: "claude plugin install cato-org/brief-command" },
      manual: {
        path: ".claude/commands/brief.md",
        steps: ["Save brief.md to .claude/commands/.", "Invoke with /brief in any session."],
      },
    },
    readme: `# /brief

A custom slash command that turns selected text into a 3-bullet executive summary.

\`\`\`
/brief
\`\`\`

Output style follows the CATO house rules — short, declarative, no hedging.`,
    related: ["press-release-drafter", "cato-style-mcp"],
  },
  {
    slug: "csv-cleaner",
    name: "csv-cleaner",
    title: "CSV Cleaner CLI",
    summary:
      "Small Python CLI for cleaning research CSVs: normalizes headers, fixes encoding, deduplicates, and flags rows with suspicious values.",
    type: "script",
    category: "internal_tool",
    tags: ["data", "cleanup", "python", "cli"],
    author: A.dchen,
    version: "0.8.1",
    license: "MIT",
    language: ["Python"],
    github: "cato-org/csv-cleaner",
    size: "6 files · 32 KB",
    installs30: 89,
    installsAll: 540,
    updated: "4 days ago",
    updated_iso: "2026-05-23",
    sparkline: [2, 3, 4, 3, 5, 7, 6, 8, 10, 12, 14, 11],
    install: {
      pip: { cmd: "pip install cato-csv-cleaner" },
      source: { cmd: "git clone https://github.com/cato-org/csv-cleaner" },
    },
    readme: `# CSV Cleaner

A small Python CLI for cleaning research CSVs.

\`\`\`bash
cato-csv clean input.csv -o clean.csv --dedupe --normalize-headers
\`\`\`

Flags rows where numeric columns contain outliers (>3σ).`,
    related: ["fec-filing-parser", "data-quality-checks"],
  },
  {
    slug: "donor-cluster-script",
    name: "donor-cluster-script",
    title: "Donor Cluster Script",
    summary:
      "Notebook + script pair that clusters donors by giving pattern using HDBSCAN. Outputs a labeled dataset and a static report.",
    type: "script",
    category: "internal_tool",
    tags: ["campaign-finance", "ml", "clustering", "python"],
    author: A.rkhan,
    version: "1.1.0",
    license: "BSD-3-Clause",
    language: ["Python", "Jupyter"],
    github: "cato-org/donor-cluster",
    size: "12 files · 90 KB",
    installs30: 22,
    installsAll: 134,
    updated: "1 month ago",
    updated_iso: "2026-04-25",
    sparkline: [1, 1, 2, 1, 2, 3, 2, 3, 4, 3, 4, 3],
    install: {
      pip: { cmd: "pip install -e git+https://github.com/cato-org/donor-cluster" },
      source: { cmd: "git clone https://github.com/cato-org/donor-cluster" },
    },
    readme: `# Donor Cluster Script

Clusters donors using HDBSCAN on a feature matrix derived from giving cadence, amount distribution, and committee mix.

## What you get

- \`donors.labeled.parquet\` — original dataset with cluster IDs
- \`report.html\` — static report with per-cluster summaries`,
    related: ["campaign-finance-explorer", "fec-filing-parser"],
  },
  {
    slug: "house-style-prompt",
    name: "house-style-prompt",
    title: "CATO House Style Prompt",
    summary:
      "Parameterized prompt template that primes any LLM (Claude, ChatGPT) to write in CATO house style. Drop in at the start of a chat.",
    type: "prompt",
    category: "internal_tool",
    tags: ["editorial", "prompt", "style-guide"],
    author: A.llindgren,
    version: "2.1",
    license: "Internal",
    language: ["Markdown"],
    github: null,
    size: "1 file · 4 KB",
    installs30: 165,
    installsAll: 988,
    updated: "2 days ago",
    updated_iso: "2026-05-25",
    sparkline: [4, 5, 6, 5, 8, 7, 11, 9, 14, 12, 18, 22],
    install: {
      prompt_template:
        "You are writing in CATO house style. {{tone}}. The audience is {{audience}}. Avoid hedging language. Prefer short, declarative sentences. Cite all factual claims inline. Topic: {{topic}}.",
      variables: [
        { name: "tone", default: "measured and analytical", hint: "tone descriptor" },
        { name: "audience", default: "policy researchers", hint: "who is reading this?" },
        { name: "topic", default: "", hint: "the topic of the piece" },
      ],
    },
    readme: `# CATO House Style Prompt

A parameterized prompt for getting any LLM into CATO voice fast.

## Variables

- \`{{tone}}\` — measured / urgent / explanatory
- \`{{audience}}\` — policy researchers / press / general public
- \`{{topic}}\` — the topic of the piece

## Usage

Paste at the start of a fresh chat. Works with Claude, ChatGPT, Gemini.`,
    related: ["cato-style-mcp", "cato-citation-formatter"],
  },
  {
    slug: "research-project-init",
    name: "research-project-init",
    title: "Research Project Init",
    summary:
      "Workflow doc describing how to spin up a new research project — file scaffolding, naming, CC config, repo template, intake checklist.",
    type: "workflow",
    category: "internal_tool",
    tags: ["workflow", "onboarding", "research"],
    author: A.arutland,
    version: "4.0",
    license: "Internal",
    language: ["Markdown"],
    github: "cato-org/handbook",
    size: "1 doc · 18 KB",
    installs30: 28,
    installsAll: 220,
    updated: "3 weeks ago",
    updated_iso: "2026-05-07",
    sparkline: [1, 2, 2, 3, 2, 4, 3, 4, 5, 4, 6, 5],
    install: {
      url: "https://handbook.cato.internal/workflows/research-project-init",
      pdf: "/downloads/research-project-init.pdf",
    },
    readme: `# Research Project Init Workflow

The standard procedure for starting a new research project at CATO. Lives in the handbook.

## Stages

1. Intake (research lead + comms)
2. Scaffold repo from \`cato-org/research-template\`
3. Configure Claude Code (\`session-start-context\` hook)
4. Schedule kickoff
5. Set milestones in the project tracker

Read this on day one of any new project.`,
    related: ["session-start-context", "note-syncer"],
  },
  {
    slug: "cato-corpus",
    name: "cato-corpus",
    title: "CATO Publications Corpus",
    summary:
      "Cleaned dataset of every CATO publication since 2008, indexed by topic, author, and date. Useful as RAG source or retrieval target.",
    type: "dataset",
    category: "internal_tool",
    tags: ["data", "corpus", "rag", "reference"],
    author: A.ewolfe,
    version: "2026.05",
    license: "Internal",
    language: ["JSONL"],
    github: null,
    size: "1 dataset · 2.1 GB",
    installs30: 19,
    installsAll: 88,
    updated: "2 days ago",
    updated_iso: "2026-05-25",
    sparkline: [0, 1, 1, 2, 1, 2, 3, 2, 4, 3, 5, 4],
    install: {
      url: "s3://cato-internal-data/corpus/2026.05/",
      source: { cmd: "aws s3 sync s3://cato-internal-data/corpus/2026.05/ ./corpus/" },
    },
    readme: `# CATO Publications Corpus

A curated, cleaned dataset of every CATO publication from 2008 onward.

## Schema

- \`id\`, \`title\`, \`authors\`, \`publication_date\`, \`type\`, \`tags\`, \`body_md\`, \`embedding_v2\`

## Updates

Refreshed weekly. The version string is \`YYYY.MM\`.`,
    related: ["cato-style-mcp"],
  },
  {
    slug: "note-syncer",
    name: "note-syncer",
    title: "Note Syncer",
    summary:
      "Subagent that watches your meeting-notes folder and keeps a per-project notes index up to date, with summaries and action items.",
    type: "subagent",
    category: "claude_code",
    tags: ["workflow", "notes", "automation"],
    author: A.dchen,
    version: "0.6.0",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/note-syncer",
    size: "2 files · 14 KB",
    installs30: 44,
    installsAll: 156,
    updated: "5 days ago",
    updated_iso: "2026-05-22",
    sparkline: [1, 2, 2, 3, 4, 3, 5, 4, 6, 5, 7, 8],
    install: {
      cli: { cmd: "claude plugin install cato-org/note-syncer" },
      manual: {
        path: ".claude/agents/note-syncer.md",
        steps: [
          "Save note-syncer.md to .claude/agents/.",
          "Set CATO_NOTES_DIR.",
          "Run as a background agent.",
        ],
      },
    },
    readme: `# Note Syncer

A subagent that watches your meeting-notes folder and keeps a project-level index in sync, with running summaries and action-item lists per project.`,
    related: ["session-start-context", "research-project-init"],
  },
  {
    slug: "regulatory-tracker-mcp",
    name: "regulatory-tracker-mcp",
    title: "Regulatory Tracker MCP",
    summary:
      "MCP server exposing tools to query federal regulatory filings (NPRMs, final rules) by topic, agency, comment period, and effective date.",
    type: "mcp",
    category: "claude_code",
    tags: ["regulation", "policy", "federal"],
    author: A.pmehta,
    version: "0.5.1",
    license: "MIT",
    language: ["Python"],
    github: "cato-org/reg-tracker-mcp",
    size: "22 files · 140 KB",
    installs30: 36,
    installsAll: 162,
    updated: "6 days ago",
    updated_iso: "2026-05-21",
    sparkline: [1, 2, 1, 3, 2, 4, 3, 5, 4, 6, 7, 6],
    install: {
      mcp_json: `{
  "mcpServers": {
    "reg-tracker": {
      "command": "uvx",
      "args": ["cato-reg-tracker"],
      "env": { "REGINFO_API_KEY": "<your-key>" }
    }
  }
}`,
      local: { cmd: "pip install cato-reg-tracker" },
    },
    readme: `# Regulatory Tracker MCP

Tools exposed:

- \`reg.search(query, agency, date_range)\`
- \`reg.comment_periods_open()\`
- \`reg.upcoming_effective_dates(within_days)\`
- \`reg.fetch_doc(document_number)\`

Backed by regulations.gov + reginfo.gov.`,
    related: ["policy-brief-drafter"],
  },
  {
    slug: "macro-data-bundle",
    name: "macro-data-bundle",
    title: "Macro Data Bundle",
    summary:
      "A plugin that bundles three MCP servers: BLS, BEA, and FRED. One install gets you economic data tools across the board.",
    type: "plugin",
    category: "claude_code",
    tags: ["economics", "data", "bls", "bea", "fred"],
    author: A.pmehta,
    version: "1.2.0",
    license: "MIT",
    language: ["TypeScript"],
    github: "cato-org/macro-data-bundle",
    size: "3 servers · 240 KB",
    installs30: 78,
    installsAll: 410,
    updated: "1 week ago",
    updated_iso: "2026-05-20",
    sparkline: [2, 3, 4, 3, 5, 6, 5, 8, 9, 7, 11, 10],
    install: {
      cli: { cmd: "claude plugin install cato-org/macro-data-bundle" },
      manual: {
        path: ".claude-plugin/",
        steps: [
          "Extract the plugin bundle into .claude-plugin/.",
          "Set BLS_API_KEY, BEA_API_KEY, FRED_API_KEY.",
          "Restart Claude Code.",
        ],
      },
    },
    readme: `# Macro Data Bundle

A plugin that installs three MCP servers in one shot:

- **BLS** — Bureau of Labor Statistics series
- **BEA** — Bureau of Economic Analysis tables
- **FRED** — Federal Reserve Economic Data

Common functions: series lookup, latest value, range, seasonal adjustment toggle.`,
    related: ["regulatory-tracker-mcp", "fec-filing-parser"],
  },
  {
    slug: "post-tool-format",
    name: "post-tool-format",
    title: "Post-Tool Auto-Format Hook",
    summary:
      "Hook that runs after Edit or Write tool calls and auto-formats the touched files (prettier / ruff / mdformat) before the diff is shown.",
    type: "hook",
    category: "claude_code",
    tags: ["workflow", "formatting", "automation"],
    author: A.jhayashi,
    version: "0.3.2",
    license: "MIT",
    language: ["TypeScript"],
    github: "cato-org/post-tool-format",
    size: "3 files · 9 KB",
    installs30: 34,
    installsAll: 102,
    updated: "4 days ago",
    updated_iso: "2026-05-23",
    sparkline: [1, 1, 2, 2, 3, 2, 4, 3, 5, 4, 6, 5],
    install: {
      cli: { cmd: "claude plugin install cato-org/post-tool-format" },
      manual: {
        path: ".claude/hooks/post-tool.ts",
        steps: [
          "Copy hook to .claude/hooks/post-tool.ts.",
          "Ensure prettier/ruff/mdformat are on PATH.",
          "Restart Claude Code.",
        ],
      },
    },
    readme: `# Post-Tool Auto-Format

Runs after Edit/Write tool calls. Detects file type and runs:

- \`*.{js,ts,tsx,jsx}\` → prettier
- \`*.py\` → ruff format
- \`*.md\` → mdformat

Diff is then shown to the user in a clean state.`,
    related: ["session-start-context"],
  },
  {
    slug: "data-quality-checks",
    name: "data-quality-checks",
    title: "Data Quality Checks",
    summary:
      "Reusable library of data-quality assertions (uniqueness, completeness, freshness, schema-stability) with rich reports.",
    type: "library",
    category: "internal_tool",
    tags: ["data", "quality", "python"],
    author: A.rkhan,
    version: "1.4.0",
    license: "BSD-3-Clause",
    language: ["Python"],
    github: "cato-org/dq-checks",
    size: "24 files · 180 KB",
    installs30: 41,
    installsAll: 280,
    updated: "2 weeks ago",
    updated_iso: "2026-05-13",
    sparkline: [2, 3, 2, 4, 5, 3, 6, 5, 7, 8, 6, 9],
    install: {
      pip: { cmd: "pip install cato-dq-checks" },
      source: { cmd: "git clone https://github.com/cato-org/dq-checks" },
    },
    readme: `# Data Quality Checks

A library of composable data-quality assertions for pandas/polars dataframes.

\`\`\`python
from cato_dq import suite, checks as c

s = suite(
    c.unique("id"),
    c.complete(["name", "email"]),
    c.fresh("ingested_at", max_age_days=2),
)
report = s.run(df)
\`\`\``,
    related: ["csv-cleaner"],
  },
  {
    slug: "media-monitor",
    name: "media-monitor",
    title: "Media Monitor",
    summary:
      "Internal web app that monitors mentions of CATO publications across mainstream press and policy outlets, with weekly digests.",
    type: "webapp",
    category: "internal_tool",
    tags: ["comms", "monitoring", "press"],
    author: A.jpark,
    version: "1.6.0",
    license: "Internal",
    language: ["Python", "Vue"],
    github: "cato-org/media-monitor",
    size: "180 files · 920 KB",
    installs30: 31,
    installsAll: 188,
    updated: "1 week ago",
    updated_iso: "2026-05-20",
    sparkline: [1, 2, 3, 2, 4, 3, 5, 6, 4, 7, 8, 6],
    install: {
      url: "https://tools.cato.internal/media-monitor",
      source: { cmd: "git clone https://github.com/cato-org/media-monitor" },
    },
    readme: `# Media Monitor

Tracks press mentions of CATO publications and authors.

- Daily ingest from press wire + RSS
- Weekly digest emailed Mondays
- Click-through analytics`,
    related: ["press-release-drafter"],
  },
  {
    slug: "oped-pitch-prompt",
    name: "oped-pitch-prompt",
    title: "Op-Ed Pitch Prompt",
    summary:
      "Prompt template for drafting op-ed pitches to major outlets. Variables for outlet, hook, author bio, and word count.",
    type: "prompt",
    category: "internal_tool",
    tags: ["comms", "op-ed", "prompt"],
    author: A.jpark,
    version: "1.0",
    license: "Internal",
    language: ["Markdown"],
    github: null,
    size: "1 file · 2 KB",
    installs30: 56,
    installsAll: 184,
    updated: "5 days ago",
    updated_iso: "2026-05-22",
    sparkline: [1, 2, 2, 3, 4, 3, 5, 6, 7, 5, 8, 9],
    install: {
      prompt_template:
        "Draft an op-ed pitch for {{outlet}} on {{topic}}. The hook is: {{hook}}. The author is {{author_bio}}. Target word count: {{word_count}}. Match {{outlet}}'s tone.",
      variables: [
        { name: "outlet", default: "The New York Times", hint: "target publication" },
        { name: "topic", default: "", hint: "the topic of the op-ed" },
        { name: "hook", default: "", hint: "why this, why now?" },
        { name: "author_bio", default: "a senior fellow at CATO", hint: "short bio line" },
        { name: "word_count", default: "900", hint: "target length" },
      ],
    },
    readme: `# Op-Ed Pitch Prompt

A parameterized prompt for writing op-ed pitches. Outlets have different tonal expectations — the template steers the LLM accordingly.`,
    related: ["press-release-drafter", "house-style-prompt"],
  },
  {
    slug: "embargo-tracker",
    name: "embargo-tracker",
    title: "Embargo Tracker",
    summary:
      "Workflow doc + script combo for managing pre-publication embargoes — who has the draft, when can they publish, who needs to be notified.",
    type: "workflow",
    category: "internal_tool",
    tags: ["comms", "embargo", "workflow"],
    author: A.jpark,
    version: "2.0",
    license: "Internal",
    language: ["Markdown"],
    github: "cato-org/handbook",
    size: "1 doc · 12 KB",
    installs30: 18,
    installsAll: 92,
    updated: "2 weeks ago",
    updated_iso: "2026-05-14",
    sparkline: [1, 1, 2, 1, 3, 2, 4, 3, 4, 3, 5, 4],
    install: {
      url: "https://handbook.cato.internal/workflows/embargo-tracker",
    },
    readme: `# Embargo Tracker Workflow

Step-by-step on managing embargoes for publications going to press partners.`,
    related: ["research-project-init", "media-monitor"],
  },
  {
    slug: "speech-prep-skill",
    name: "speech-prep-skill",
    title: "Speech Prep",
    summary:
      "Skill that prepares a 20-minute speech from a draft paper — outline, talking points, anticipated Q&A, and a one-page handout.",
    type: "skill",
    category: "claude_code",
    tags: ["speeches", "comms", "prep"],
    author: A.jpark,
    version: "0.9.0",
    license: "MIT",
    language: ["Markdown"],
    github: "cato-org/speech-prep",
    size: "1 file · 7 KB",
    installs30: 26,
    installsAll: 88,
    updated: "1 week ago",
    updated_iso: "2026-05-19",
    sparkline: [1, 1, 2, 2, 3, 2, 4, 3, 4, 3, 5, 4],
    install: {
      cli: { cmd: "claude plugin install cato-org/speech-prep" },
      manual: {
        path: ".claude/skills/speech-prep.md",
        steps: [
          "Download speech-prep.md.",
          "Place in .claude/skills/.",
          "Invoke with a paper file as input.",
        ],
      },
    },
    readme: `# Speech Prep

Turns a draft paper into a complete speech prep packet.`,
    related: ["policy-brief-drafter", "press-release-drafter"],
  },
  {
    slug: "legislative-tracker",
    name: "legislative-tracker",
    title: "Legislative Tracker",
    summary:
      "Internal web app tracking federal bills CATO has positions on. Status, scheduled votes, lobbyist comments, and historical analogs.",
    type: "webapp",
    category: "internal_tool",
    tags: ["legislation", "tracking", "policy"],
    author: A.pmehta,
    version: "1.3.0",
    license: "Internal",
    language: ["TypeScript"],
    github: "cato-org/legislative-tracker",
    size: "92 files · 580 KB",
    installs30: 49,
    installsAll: 320,
    updated: "3 days ago",
    updated_iso: "2026-05-24",
    sparkline: [2, 3, 4, 3, 5, 4, 6, 7, 5, 8, 9, 11],
    install: {
      url: "https://tools.cato.internal/legislative-tracker",
      source: { cmd: "git clone https://github.com/cato-org/legislative-tracker" },
    },
    readme: `# Legislative Tracker

Tracks all federal bills CATO has taken a position on, with current status and scheduled actions.`,
    related: ["regulatory-tracker-mcp"],
  },
];

export const TAG_COUNTS: Record<string, number> = (() => {
  const m: Record<string, number> = {};
  for (const a of ASSETS) for (const t of a.tags) m[t] = (m[t] || 0) + 1;
  return m;
})();

export const TOP_TAGS: TagCount[] = Object.entries(TAG_COUNTS)
  .sort((a, b) => b[1] - a[1])
  .map(([tag, count]) => ({ tag, count }));
