from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.enums import AssetType, Category, SourceKind, UserRole
from app.models.user import User

AUTHORS: list[dict[str, Any]] = [
    {
        "handle": "sgreene",
        "display_name": "Sarah Greene",
        "role_label": "Senior Policy Analyst",
        "av": "SG",
        "color": "oklch(0.55 0.13 30)",
        "github_id": 1000001,
        "github_login": "sgreene",
    },
    {
        "handle": "mtorres",
        "display_name": "Mike Torres",
        "role_label": "Research Engineer",
        "av": "MT",
        "color": "oklch(0.50 0.10 240)",
        "github_id": 1000002,
        "github_login": "mtorres",
    },
    {
        "handle": "jpark",
        "display_name": "Jenny Park",
        "role_label": "Comms Director",
        "av": "JP",
        "color": "oklch(0.55 0.11 50)",
        "github_id": 1000003,
        "github_login": "jpark",
    },
    {
        "handle": "rkhan",
        "display_name": "Rashid Khan",
        "role_label": "Data Scientist",
        "av": "RK",
        "color": "oklch(0.48 0.09 200)",
        "github_id": 1000004,
        "github_login": "rkhan",
    },
    {
        "handle": "ewolfe",
        "display_name": "Elena Wolfe",
        "role_label": "AI Engineer",
        "av": "EW",
        "color": "oklch(0.45 0.08 60)",
        "github_id": 1000005,
        "github_login": "ewolfe",
    },
    {
        "handle": "dchen",
        "display_name": "David Chen",
        "role_label": "Junior Fellow",
        "av": "DC",
        "color": "oklch(0.52 0.10 140)",
        "github_id": 1000006,
        "github_login": "dchen",
    },
    {
        "handle": "pmehta",
        "display_name": "Priya Mehta",
        "role_label": "Senior Fellow, Economics",
        "av": "PM",
        "color": "oklch(0.50 0.09 320)",
        "github_id": 1000007,
        "github_login": "pmehta",
    },
    {
        "handle": "arutland",
        "display_name": "Alex Rutland",
        "role_label": "Sr. Director, Applied AI",
        "av": "AR",
        "color": "oklch(0.45 0.08 30)",
        "github_id": 1000008,
        "github_login": "arutland",
        "role": UserRole.ADMIN,
    },
    {
        "handle": "llindgren",
        "display_name": "Linnea Lindgren",
        "role_label": "Editorial Lead",
        "av": "LL",
        "color": "oklch(0.50 0.07 100)",
        "github_id": 1000009,
        "github_login": "llindgren",
    },
    {
        "handle": "jhayashi",
        "display_name": "Jun Hayashi",
        "role_label": "Comms Engineer",
        "av": "JH",
        "color": "oklch(0.48 0.11 200)",
        "github_id": 1000010,
        "github_login": "jhayashi",
    },
]

# fmt: off
ASSETS: list[dict[str, Any]] = [
    # 1 ─ policy-brief-drafter
    {
        "slug": "policy-brief-drafter",
        "name": "policy-brief-drafter",
        "title": "Policy Brief Drafter",
        "summary": (
            "Drafts a 1,200-word policy brief from a research question and 3–8 source links, "  # noqa: RUF001
            "with house-style citations and an executive summary."
        ),
        "description_markdown": (
            "# Policy Brief Drafter\n"
            "\n"
            "A Claude Code **skill** that produces a CATO house-style policy brief from a research question and a small set of source documents.\n"
            "\n"
            "## When to use\n"
            "\n"
            "Call this skill when you have:\n"
            "- A clearly framed research question\n"
            "- 3–8 source links or files (PDFs, URLs, datasets)\n"  # noqa: RUF001
            "- 5–15 minutes to review a draft\n"  # noqa: RUF001
            "\n"
            "## What it produces\n"
            "\n"
            "A ~1,200-word brief with:\n"
            "1. Executive summary (3 bullets)\n"
            "2. Background (1–2 paragraphs)\n"  # noqa: RUF001
            "3. Findings (3–5 with inline citations)\n"  # noqa: RUF001
            "4. Policy implications\n"
            "5. Citations in CATO style\n"
            "\n"
            "## Example\n"
            "\n"
            "> Use the policy-brief-drafter skill to draft a brief on\n"
            "> the labor-market effects of remote work, citing the\n"
            "> attached BLS and OECD reports.\n"
            "\n"
            "## Configuration\n"
            "\n"
            "Front-matter options in the skill file let you adjust:\n"
            "\n"
            "```yaml\n"
            "---\n"
            "length: short | standard | long   # default: standard\n"
            "audience: lay | technical | press # default: lay\n"
            "style: cato_house | journal       # default: cato_house\n"
            "---\n"
            "```\n"
            "\n"
            "## Known limitations\n"
            "\n"
            "- Doesn't fact-check sources — pair with `fact-checker-agent`\n"
            "- Citation formatting assumes CATO style guide v3.1\n"
            "- Will refuse if fewer than 3 sources are supplied"
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SKILL,
        "tags": ["writing", "policy", "research", "drafting"],
        "author_handle": "sgreene",
        "version": "2.4.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/policy-brief-drafter",
        "source": SourceKind.GITHUB,
        "size": "1 file · 12 KB",
        "install": {
            "cli": {
                "cmd": "claude plugin install cato-org/policy-brief-drafter",
                "note": "Installs the skill globally into your Claude Code config.",
            },
            "manual": {
                "path": ".claude/skills/policy-brief-drafter.md",
                "steps": [
                    "Download policy-brief-drafter.md from the repo.",
                    "Place the file in your project's .claude/skills/ directory.",
                    "Restart Claude Code, or run /reload-skills.",
                    "Invoke the skill by name from any Claude Code session.",
                ],
            },
        },
        "sparkline": [3, 5, 4, 8, 11, 9, 14, 18, 21, 26, 24, 32],
        "featured": True,
    },
    # 2 ─ fact-checker-agent
    {
        "slug": "fact-checker-agent",
        "name": "fact-checker-agent",
        "title": "Fact-Checker Agent",
        "summary": (
            'Subagent that audits a draft for unsupported claims, returning a per-claim verdict'
            ' with source links or "no evidence found".'
        ),
        "description_markdown": (
            "# Fact-Checker Agent\n"
            "\n"
            "A specialized subagent that audits a draft document for unsupported factual claims.\n"
            "\n"
            "## How it works\n"
            "\n"
            "The agent reads your draft, extracts each substantive factual claim, and for each one:\n"
            "1. Searches the provided source set (and the web if configured)\n"
            "2. Assigns a verdict: `supported` / `partially-supported` / `unsupported` / `contradicted`\n"
            "3. Cites the supporting passage or notes \"no evidence found\"\n"
            "\n"
            "## Usage\n"
            "\n"
            "```\n"
            "/agent fact-checker --draft ./draft.md --sources ./sources/\n"
            "```\n"
            "\n"
            "## Output format\n"
            "\n"
            "Returns a markdown report with one section per claim, plus a summary table of verdict counts."
            " Pair with `policy-brief-drafter` for a draft→audit loop.\n"
            "\n"
            "## Tuning\n"
            "\n"
            "- `--strictness=loose|normal|strict` — controls what counts as a \"claim\"\n"
            "- `--web=on|off` — whether to allow web fallback when local sources don't cover a claim"
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SUBAGENT,
        "tags": ["research", "editorial", "verification"],
        "author_handle": "mtorres",
        "version": "1.1.3",
        "license": "Apache-2.0",
        "language": ["Markdown"],
        "github": "cato-org/fact-checker-agent",
        "source": SourceKind.GITHUB,
        "size": "1 file · 8 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/fact-checker-agent"},
            "manual": {
                "path": ".claude/agents/fact-checker.md",
                "steps": [
                    "Save fact-checker.md to .claude/agents/ in your project.",
                    "Reference it in subagent calls or via the /agent command.",
                ],
            },
        },
        "sparkline": [2, 4, 3, 6, 7, 11, 9, 14, 12, 18, 22, 19],
        "featured": True,
    },
    # 3 ─ cato-style-mcp
    {
        "slug": "cato-style-mcp",
        "name": "cato-style-mcp",
        "title": "CATO Style Guide MCP",
        "summary": (
            "Exposes the CATO editorial style guide as MCP tools: style lookups, term checks,"
            " and full doc validation against the house rules."
        ),
        "description_markdown": (
            "# CATO Style Guide MCP\n"
            "\n"
            "An MCP server that exposes the institute's editorial style guide as callable tools.\n"
            "\n"
            "## Tools exposed\n"
            "\n"
            "- `style.lookup(term)` — returns the house entry for a term (\"acceptable\" / \"avoid\" / \"context\")\n"
            "- `style.check(text)` — scans a passage and returns a list of flagged spans\n"
            "- `style.full_doc(markdown)` — validates an entire doc, returns a report\n"
            "\n"
            "## Use cases\n"
            "\n"
            "- Inside a drafting flow: validate-as-you-write\n"
            "- Inside the publishing pipeline: hard-fail on critical violations\n"
            "- Inside review: produce a reviewer-friendly diff"
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.MCP,
        "tags": ["editorial", "style-guide", "comms"],
        "author_handle": "llindgren",
        "version": "0.9.2",
        "license": "MIT",
        "language": ["TypeScript"],
        "github": "cato-org/cato-style-mcp",
        "source": SourceKind.GITHUB,
        "size": "14 files · 86 KB",
        "install": {
            "mcp_json": (
                '{\n'
                '  "mcpServers": {\n'
                '    "cato-style": {\n'
                '      "command": "npx",\n'
                '      "args": ["-y", "@cato/style-mcp"],\n'
                '      "env": { "CATO_STYLE_VERSION": "3.1" }\n'
                '    }\n'
                '  }\n'
                '}'
            ),
            "local": {"cmd": "npm install -g @cato/style-mcp"},
        },
        "sparkline": [1, 2, 4, 3, 5, 7, 6, 9, 11, 8, 14, 12],
        "featured": False,
    },
    # 4 ─ cato-citation-formatter
    {
        "slug": "cato-citation-formatter",
        "name": "cato-citation-formatter",
        "title": "Citation Formatter (CATO style)",
        "summary": (
            "Skill that reformats a list of references into CATO's house citation style —"
            " handles books, journal articles, gov reports, and web sources."
        ),
        "description_markdown": (
            "# CATO Citation Formatter\n"
            "\n"
            "Pasted a bibliography? Get it in CATO house style.\n"
            "\n"
            "## Supports\n"
            "\n"
            "- Books, edited volumes, chapters\n"
            "- Journal articles (incl. preprints)\n"
            "- Government reports & legislation\n"
            "- Web sources & datasets\n"
            "- Mixed lists"
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SKILL,
        "tags": ["editorial", "citations", "writing"],
        "author_handle": "llindgren",
        "version": "1.2.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/citation-formatter",
        "source": SourceKind.GITHUB,
        "size": "1 file · 6 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/citation-formatter"},
            "manual": {
                "path": ".claude/skills/citation-formatter.md",
                "steps": [
                    "Download the skill file.",
                    "Place in .claude/skills/.",
                    "Invoke by name.",
                ],
            },
        },
        "sparkline": [2, 3, 5, 4, 7, 6, 9, 8, 11, 13, 16, 14],
        "featured": False,
    },
    # 5 ─ campaign-finance-explorer
    {
        "slug": "campaign-finance-explorer",
        "name": "campaign-finance-explorer",
        "title": "Campaign Finance Explorer",
        "summary": (
            "Small internal web app for exploring FEC filings — filter by committee, candidate,"
            " cycle; surfaces unusual donation patterns."
        ),
        "description_markdown": (
            "# Campaign Finance Explorer\n"
            "\n"
            "A small internal app for exploring FEC filings.\n"
            "\n"
            "## Features\n"
            "\n"
            "- Filter by committee, candidate, cycle, geography\n"
            "- Donation-pattern anomaly detection (z-score against committee baseline)\n"
            "- Export to CSV / Parquet\n"
            "- Saved views\n"
            "\n"
            "## Hosting\n"
            "\n"
            "Internal-only. Auth via CATO SSO. See ops handbook for VPN requirements."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.WEBAPP,
        "tags": ["campaign-finance", "data", "fec"],
        "author_handle": "rkhan",
        "version": "2.0.1",
        "license": "Internal",
        "language": ["Python", "TypeScript"],
        "github": "cato-org/campaign-finance-explorer",
        "source": SourceKind.GITHUB,
        "size": "210 files · 1.4 MB",
        "install": {
            "url": "https://tools.cato.internal/campaign-finance",
            "source": {"cmd": "git clone https://github.com/cato-org/campaign-finance-explorer"},
        },
        "sparkline": [4, 6, 5, 8, 7, 11, 9, 12, 14, 18, 20, 17],
        "featured": True,
    },
    # 6 ─ fec-filing-parser
    {
        "slug": "fec-filing-parser",
        "name": "fec-filing-parser",
        "title": "FEC Filing Parser",
        "summary": (
            "Python library that parses FEC Form 3 / 3X / 3P filings into typed Python objects."
            " Handles all amendments since 2002."
        ),
        "description_markdown": (
            "# FEC Filing Parser\n"
            "\n"
            "Type-safe Python parser for FEC Forms 3 / 3X / 3P.\n"
            "\n"
            "## Install\n"
            "\n"
            "```bash\n"
            "pip install cato-fec-parser\n"
            "```\n"
            "\n"
            "## Quick start\n"
            "\n"
            "```python\n"
            "from cato_fec import parse_filing\n"
            "\n"
            "f = parse_filing(\"forms/12345.txt\")\n"
            "print(f.committee_name)\n"
            "for tx in f.transactions:\n"
            "    if tx.amount > 5000:\n"
            "        print(tx)\n"
            "```"
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.LIBRARY,
        "tags": ["campaign-finance", "fec", "data", "python"],
        "author_handle": "rkhan",
        "version": "3.2.1",
        "license": "BSD-3-Clause",
        "language": ["Python"],
        "github": "cato-org/fec-filing-parser",
        "source": SourceKind.GITHUB,
        "size": "32 files · 220 KB",
        "install": {
            "pip": {"cmd": "pip install cato-fec-parser"},
            "source": {"cmd": "git clone https://github.com/cato-org/fec-filing-parser"},
        },
        "sparkline": [1, 2, 3, 2, 4, 5, 4, 6, 5, 7, 8, 6],
        "featured": False,
    },
    # 7 ─ press-release-drafter
    {
        "slug": "press-release-drafter",
        "name": "press-release-drafter",
        "title": "Press Release Drafter",
        "summary": (
            "Skill for drafting a press release from a research finding — produces headline,"
            " lede, body, quotes, and boilerplate ready for the comms team."
        ),
        "description_markdown": (
            "# Press Release Drafter\n"
            "\n"
            "Produces a CATO-style press release in five sections: headline, dateline, lede, body, boilerplate.\n"
            "\n"
            "## Inputs needed\n"
            "\n"
            "- The research finding (1–3 sentences)\n"  # noqa: RUF001
            "- The lead author and their title\n"
            "- An optional quote to include verbatim\n"
            "- The intended publication date\n"
            "\n"
            "## Output\n"
            "\n"
            "Markdown formatted for the comms team's intake form."
            " Pairs well with `cato-style-mcp` for inline validation."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SKILL,
        "tags": ["comms", "writing", "press"],
        "author_handle": "jpark",
        "version": "1.0.4",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/press-release-drafter",
        "source": SourceKind.GITHUB,
        "size": "1 file · 9 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/press-release-drafter"},
            "manual": {
                "path": ".claude/skills/press-release.md",
                "steps": [
                    "Download the skill.",
                    "Place in .claude/skills/.",
                    "Invoke by name with your finding as the prompt.",
                ],
            },
        },
        "sparkline": [1, 2, 2, 4, 3, 5, 6, 5, 8, 7, 10, 9],
        "featured": False,
    },
    # 8 ─ session-start-context
    {
        "slug": "session-start-context",
        "name": "session-start-context",
        "title": "Session-Start Context Loader",
        "summary": (
            "Hook that fires at session start, injecting the current research project's context"
            " file and recent meeting notes into Claude's context."
        ),
        "description_markdown": (
            "# Session-Start Context Loader\n"
            "\n"
            "A Claude Code hook that fires on `session.start` and:\n"
            "\n"
            "1. Detects the current research project from cwd\n"
            "2. Loads `project.cato.md` if present\n"
            "3. Pulls the last 3 meeting-note files from the project's `/notes` directory\n"
            "4. Injects all of the above as system context\n"
            "\n"
            "Saves the manual \"let me catch you up\" preamble at the start of every session."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.HOOK,
        "tags": ["workflow", "context", "automation"],
        "author_handle": "ewolfe",
        "version": "0.4.0",
        "license": "MIT",
        "language": ["TypeScript"],
        "github": "cato-org/session-start-context",
        "source": SourceKind.GITHUB,
        "size": "4 files · 18 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/session-start-context"},
            "manual": {
                "path": ".claude/hooks/session-start.ts",
                "steps": [
                    "Copy session-start.ts into .claude/hooks/.",
                    "Configure CATO_PROJECT_ROOT in your env.",
                    "Restart Claude Code.",
                ],
            },
        },
        "sparkline": [1, 1, 2, 3, 2, 4, 3, 5, 6, 5, 7, 8],
        "featured": False,
    },
    # 9 ─ brief-command
    {
        "slug": "brief-command",
        "name": "/brief",
        "title": "/brief slash command",
        "summary": (
            "Slash command that turns the current selection into a 3-bullet executive summary"
            " in CATO voice. Fast."
        ),
        "description_markdown": (
            "# /brief\n"
            "\n"
            "A custom slash command that turns selected text into a 3-bullet executive summary.\n"
            "\n"
            "```\n"
            "/brief\n"
            "```\n"
            "\n"
            "Output style follows the CATO house rules — short, declarative, no hedging."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SLASH,
        "tags": ["comms", "summarize", "writing"],
        "author_handle": "jpark",
        "version": "1.0.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/brief-command",
        "source": SourceKind.GITHUB,
        "size": "1 file · 3 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/brief-command"},
            "manual": {
                "path": ".claude/commands/brief.md",
                "steps": [
                    "Save brief.md to .claude/commands/.",
                    "Invoke with /brief in any session.",
                ],
            },
        },
        "sparkline": [3, 4, 6, 5, 7, 8, 6, 11, 13, 10, 16, 14],
        "featured": False,
    },
    # 10 ─ csv-cleaner
    {
        "slug": "csv-cleaner",
        "name": "csv-cleaner",
        "title": "CSV Cleaner CLI",
        "summary": (
            "Small Python CLI for cleaning research CSVs: normalizes headers, fixes encoding,"
            " deduplicates, and flags rows with suspicious values."
        ),
        "description_markdown": (
            "# CSV Cleaner\n"
            "\n"
            "A small Python CLI for cleaning research CSVs.\n"
            "\n"
            "```bash\n"
            "cato-csv clean input.csv -o clean.csv --dedupe --normalize-headers\n"
            "```\n"
            "\n"
            "Flags rows where numeric columns contain outliers (>3σ)."  # noqa: RUF001
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.SCRIPT,
        "tags": ["data", "cleanup", "python", "cli"],
        "author_handle": "dchen",
        "version": "0.8.1",
        "license": "MIT",
        "language": ["Python"],
        "github": "cato-org/csv-cleaner",
        "source": SourceKind.GITHUB,
        "size": "6 files · 32 KB",
        "install": {
            "pip": {"cmd": "pip install cato-csv-cleaner"},
            "source": {"cmd": "git clone https://github.com/cato-org/csv-cleaner"},
        },
        "sparkline": [2, 3, 4, 3, 5, 7, 6, 8, 10, 12, 14, 11],
        "featured": False,
    },
    # 11 ─ donor-cluster-script
    {
        "slug": "donor-cluster-script",
        "name": "donor-cluster-script",
        "title": "Donor Cluster Script",
        "summary": (
            "Notebook + script pair that clusters donors by giving pattern using HDBSCAN."
            " Outputs a labeled dataset and a static report."
        ),
        "description_markdown": (
            "# Donor Cluster Script\n"
            "\n"
            "Clusters donors using HDBSCAN on a feature matrix derived from giving cadence,"
            " amount distribution, and committee mix.\n"
            "\n"
            "## What you get\n"
            "\n"
            "- `donors.labeled.parquet` — original dataset with cluster IDs\n"
            "- `report.html` — static report with per-cluster summaries"
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.SCRIPT,
        "tags": ["campaign-finance", "ml", "clustering", "python"],
        "author_handle": "rkhan",
        "version": "1.1.0",
        "license": "BSD-3-Clause",
        "language": ["Python", "Jupyter"],
        "github": "cato-org/donor-cluster",
        "source": SourceKind.GITHUB,
        "size": "12 files · 90 KB",
        "install": {
            "pip": {"cmd": "pip install -e git+https://github.com/cato-org/donor-cluster"},
            "source": {"cmd": "git clone https://github.com/cato-org/donor-cluster"},
        },
        "sparkline": [1, 1, 2, 1, 2, 3, 2, 3, 4, 3, 4, 3],
        "featured": False,
    },
    # 12 ─ house-style-prompt
    {
        "slug": "house-style-prompt",
        "name": "house-style-prompt",
        "title": "CATO House Style Prompt",
        "summary": (
            "Parameterized prompt template that primes any LLM (Claude, ChatGPT) to write in"
            " CATO house style. Drop in at the start of a chat."
        ),
        "description_markdown": (
            "# CATO House Style Prompt\n"
            "\n"
            "A parameterized prompt for getting any LLM into CATO voice fast.\n"
            "\n"
            "## Variables\n"
            "\n"
            "- `{{tone}}` — measured / urgent / explanatory\n"
            "- `{{audience}}` — policy researchers / press / general public\n"
            "- `{{topic}}` — the topic of the piece\n"
            "\n"
            "## Usage\n"
            "\n"
            "Paste at the start of a fresh chat. Works with Claude, ChatGPT, Gemini."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.PROMPT,
        "tags": ["editorial", "prompt", "style-guide"],
        "author_handle": "llindgren",
        "version": "2.1",
        "license": "Internal",
        "language": ["Markdown"],
        "github": None,
        "source": SourceKind.MANUAL,
        "size": "1 file · 4 KB",
        "install": {
            "prompt_template": (
                "You are writing in CATO house style. {{tone}}. The audience is {{audience}}."
                " Avoid hedging language. Prefer short, declarative sentences."
                " Cite all factual claims inline. Topic: {{topic}}."
            ),
            "variables": [
                {"name": "tone", "default": "measured and analytical", "hint": "tone descriptor"},
                {"name": "audience", "default": "policy researchers", "hint": "who is reading this?"},
                {"name": "topic", "default": "", "hint": "the topic of the piece"},
            ],
        },
        "sparkline": [4, 5, 6, 5, 8, 7, 11, 9, 14, 12, 18, 22],
        "featured": False,
    },
    # 13 ─ research-project-init
    {
        "slug": "research-project-init",
        "name": "research-project-init",
        "title": "Research Project Init",
        "summary": (
            "Workflow doc describing how to spin up a new research project — file scaffolding,"
            " naming, CC config, repo template, intake checklist."
        ),
        "description_markdown": (
            "# Research Project Init Workflow\n"
            "\n"
            "The standard procedure for starting a new research project at CATO. Lives in the handbook.\n"
            "\n"
            "## Stages\n"
            "\n"
            "1. Intake (research lead + comms)\n"
            "2. Scaffold repo from `cato-org/research-template`\n"
            "3. Configure Claude Code (`session-start-context` hook)\n"
            "4. Schedule kickoff\n"
            "5. Set milestones in the project tracker\n"
            "\n"
            "Read this on day one of any new project."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.WORKFLOW,
        "tags": ["workflow", "onboarding", "research"],
        "author_handle": "arutland",
        "version": "4.0",
        "license": "Internal",
        "language": ["Markdown"],
        "github": "cato-org/handbook",
        "source": SourceKind.GITHUB,
        "size": "1 doc · 18 KB",
        "install": {
            "url": "https://handbook.cato.internal/workflows/research-project-init",
            "pdf": "/downloads/research-project-init.pdf",
        },
        "sparkline": [1, 2, 2, 3, 2, 4, 3, 4, 5, 4, 6, 5],
        "featured": False,
    },
    # 14 ─ cato-corpus
    {
        "slug": "cato-corpus",
        "name": "cato-corpus",
        "title": "CATO Publications Corpus",
        "summary": (
            "Cleaned dataset of every CATO publication since 2008, indexed by topic, author,"
            " and date. Useful as RAG source or retrieval target."
        ),
        "description_markdown": (
            "# CATO Publications Corpus\n"
            "\n"
            "A curated, cleaned dataset of every CATO publication from 2008 onward.\n"
            "\n"
            "## Schema\n"
            "\n"
            "- `id`, `title`, `authors`, `publication_date`, `type`, `tags`, `body_md`, `embedding_v2`\n"
            "\n"
            "## Updates\n"
            "\n"
            "Refreshed weekly. The version string is `YYYY.MM`."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.DATASET,
        "tags": ["data", "corpus", "rag", "reference"],
        "author_handle": "ewolfe",
        "version": "2026.05",
        "license": "Internal",
        "language": ["JSONL"],
        "github": None,
        "source": SourceKind.MANUAL,
        "size": "1 dataset · 2.1 GB",
        "install": {
            "url": "s3://cato-internal-data/corpus/2026.05/",
            "source": {"cmd": "aws s3 sync s3://cato-internal-data/corpus/2026.05/ ./corpus/"},
        },
        "sparkline": [0, 1, 1, 2, 1, 2, 3, 2, 4, 3, 5, 4],
        "featured": False,
    },
    # 15 ─ note-syncer
    {
        "slug": "note-syncer",
        "name": "note-syncer",
        "title": "Note Syncer",
        "summary": (
            "Subagent that watches your meeting-notes folder and keeps a per-project notes index"
            " up to date, with summaries and action items."
        ),
        "description_markdown": (
            "# Note Syncer\n"
            "\n"
            "A subagent that watches your meeting-notes folder and keeps a project-level index"
            " in sync, with running summaries and action-item lists per project."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SUBAGENT,
        "tags": ["workflow", "notes", "automation"],
        "author_handle": "dchen",
        "version": "0.6.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/note-syncer",
        "source": SourceKind.GITHUB,
        "size": "2 files · 14 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/note-syncer"},
            "manual": {
                "path": ".claude/agents/note-syncer.md",
                "steps": [
                    "Save note-syncer.md to .claude/agents/.",
                    "Set CATO_NOTES_DIR.",
                    "Run as a background agent.",
                ],
            },
        },
        "sparkline": [1, 2, 2, 3, 4, 3, 5, 4, 6, 5, 7, 8],
        "featured": False,
    },
    # 16 ─ regulatory-tracker-mcp
    {
        "slug": "regulatory-tracker-mcp",
        "name": "regulatory-tracker-mcp",
        "title": "Regulatory Tracker MCP",
        "summary": (
            "MCP server exposing tools to query federal regulatory filings (NPRMs, final rules)"
            " by topic, agency, comment period, and effective date."
        ),
        "description_markdown": (
            "# Regulatory Tracker MCP\n"
            "\n"
            "Tools exposed:\n"
            "\n"
            "- `reg.search(query, agency, date_range)`\n"
            "- `reg.comment_periods_open()`\n"
            "- `reg.upcoming_effective_dates(within_days)`\n"
            "- `reg.fetch_doc(document_number)`\n"
            "\n"
            "Backed by regulations.gov + reginfo.gov."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.MCP,
        "tags": ["regulation", "policy", "federal"],
        "author_handle": "pmehta",
        "version": "0.5.1",
        "license": "MIT",
        "language": ["Python"],
        "github": "cato-org/reg-tracker-mcp",
        "source": SourceKind.GITHUB,
        "size": "22 files · 140 KB",
        "install": {
            "mcp_json": (
                '{\n'
                '  "mcpServers": {\n'
                '    "reg-tracker": {\n'
                '      "command": "uvx",\n'
                '      "args": ["cato-reg-tracker"],\n'
                '      "env": { "REGINFO_API_KEY": "<your-key>" }\n'
                '    }\n'
                '  }\n'
                '}'
            ),
            "local": {"cmd": "pip install cato-reg-tracker"},
        },
        "sparkline": [1, 2, 1, 3, 2, 4, 3, 5, 4, 6, 7, 6],
        "featured": False,
    },
    # 17 ─ macro-data-bundle
    {
        "slug": "macro-data-bundle",
        "name": "macro-data-bundle",
        "title": "Macro Data Bundle",
        "summary": (
            "A plugin that bundles three MCP servers: BLS, BEA, and FRED."
            " One install gets you economic data tools across the board."
        ),
        "description_markdown": (
            "# Macro Data Bundle\n"
            "\n"
            "A plugin that installs three MCP servers in one shot:\n"
            "\n"
            "- **BLS** — Bureau of Labor Statistics series\n"
            "- **BEA** — Bureau of Economic Analysis tables\n"
            "- **FRED** — Federal Reserve Economic Data\n"
            "\n"
            "Common functions: series lookup, latest value, range, seasonal adjustment toggle."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.PLUGIN,
        "tags": ["economics", "data", "bls", "bea", "fred"],
        "author_handle": "pmehta",
        "version": "1.2.0",
        "license": "MIT",
        "language": ["TypeScript"],
        "github": "cato-org/macro-data-bundle",
        "source": SourceKind.GITHUB,
        "size": "3 servers · 240 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/macro-data-bundle"},
            "manual": {
                "path": ".claude-plugin/",
                "steps": [
                    "Extract the plugin bundle into .claude-plugin/.",
                    "Set BLS_API_KEY, BEA_API_KEY, FRED_API_KEY.",
                    "Restart Claude Code.",
                ],
            },
        },
        "sparkline": [2, 3, 4, 3, 5, 6, 5, 8, 9, 7, 11, 10],
        "featured": False,
    },
    # 18 ─ post-tool-format
    {
        "slug": "post-tool-format",
        "name": "post-tool-format",
        "title": "Post-Tool Auto-Format Hook",
        "summary": (
            "Hook that runs after Edit or Write tool calls and auto-formats the touched files"
            " (prettier / ruff / mdformat) before the diff is shown."
        ),
        "description_markdown": (
            "# Post-Tool Auto-Format\n"
            "\n"
            "Runs after Edit/Write tool calls. Detects file type and runs:\n"
            "\n"
            "- `*.{js,ts,tsx,jsx}` → prettier\n"
            "- `*.py` → ruff format\n"
            "- `*.md` → mdformat\n"
            "\n"
            "Diff is then shown to the user in a clean state."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.HOOK,
        "tags": ["workflow", "formatting", "automation"],
        "author_handle": "jhayashi",
        "version": "0.3.2",
        "license": "MIT",
        "language": ["TypeScript"],
        "github": "cato-org/post-tool-format",
        "source": SourceKind.GITHUB,
        "size": "3 files · 9 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/post-tool-format"},
            "manual": {
                "path": ".claude/hooks/post-tool.ts",
                "steps": [
                    "Copy hook to .claude/hooks/post-tool.ts.",
                    "Ensure prettier/ruff/mdformat are on PATH.",
                    "Restart Claude Code.",
                ],
            },
        },
        "sparkline": [1, 1, 2, 2, 3, 2, 4, 3, 5, 4, 6, 5],
        "featured": False,
    },
    # 19 ─ data-quality-checks
    {
        "slug": "data-quality-checks",
        "name": "data-quality-checks",
        "title": "Data Quality Checks",
        "summary": (
            "Reusable library of data-quality assertions (uniqueness, completeness, freshness,"
            " schema-stability) with rich reports."
        ),
        "description_markdown": (
            "# Data Quality Checks\n"
            "\n"
            "A library of composable data-quality assertions for pandas/polars dataframes.\n"
            "\n"
            "```python\n"
            "from cato_dq import suite, checks as c\n"
            "\n"
            "s = suite(\n"
            "    c.unique(\"id\"),\n"
            "    c.complete([\"name\", \"email\"]),\n"
            "    c.fresh(\"ingested_at\", max_age_days=2),\n"
            ")\n"
            "report = s.run(df)\n"
            "```"
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.LIBRARY,
        "tags": ["data", "quality", "python"],
        "author_handle": "rkhan",
        "version": "1.4.0",
        "license": "BSD-3-Clause",
        "language": ["Python"],
        "github": "cato-org/dq-checks",
        "source": SourceKind.GITHUB,
        "size": "24 files · 180 KB",
        "install": {
            "pip": {"cmd": "pip install cato-dq-checks"},
            "source": {"cmd": "git clone https://github.com/cato-org/dq-checks"},
        },
        "sparkline": [2, 3, 2, 4, 5, 3, 6, 5, 7, 8, 6, 9],
        "featured": False,
    },
    # 20 ─ media-monitor
    {
        "slug": "media-monitor",
        "name": "media-monitor",
        "title": "Media Monitor",
        "summary": (
            "Internal web app that monitors mentions of CATO publications across mainstream press"
            " and policy outlets, with weekly digests."
        ),
        "description_markdown": (
            "# Media Monitor\n"
            "\n"
            "Tracks press mentions of CATO publications and authors.\n"
            "\n"
            "- Daily ingest from press wire + RSS\n"
            "- Weekly digest emailed Mondays\n"
            "- Click-through analytics"
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.WEBAPP,
        "tags": ["comms", "monitoring", "press"],
        "author_handle": "jpark",
        "version": "1.6.0",
        "license": "Internal",
        "language": ["Python", "Vue"],
        "github": "cato-org/media-monitor",
        "source": SourceKind.GITHUB,
        "size": "180 files · 920 KB",
        "install": {
            "url": "https://tools.cato.internal/media-monitor",
            "source": {"cmd": "git clone https://github.com/cato-org/media-monitor"},
        },
        "sparkline": [1, 2, 3, 2, 4, 3, 5, 6, 4, 7, 8, 6],
        "featured": False,
    },
    # 21 ─ oped-pitch-prompt
    {
        "slug": "oped-pitch-prompt",
        "name": "oped-pitch-prompt",
        "title": "Op-Ed Pitch Prompt",
        "summary": (
            "Prompt template for drafting op-ed pitches to major outlets."
            " Variables for outlet, hook, author bio, and word count."
        ),
        "description_markdown": (
            "# Op-Ed Pitch Prompt\n"
            "\n"
            "A parameterized prompt for writing op-ed pitches."
            " Outlets have different tonal expectations — the template steers the LLM accordingly."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.PROMPT,
        "tags": ["comms", "op-ed", "prompt"],
        "author_handle": "jpark",
        "version": "1.0",
        "license": "Internal",
        "language": ["Markdown"],
        "github": None,
        "source": SourceKind.MANUAL,
        "size": "1 file · 2 KB",
        "install": {
            "prompt_template": (
                "Draft an op-ed pitch for {{outlet}} on {{topic}}. The hook is: {{hook}}."
                " The author is {{author_bio}}. Target word count: {{word_count}}."
                " Match {{outlet}}'s tone."
            ),
            "variables": [
                {"name": "outlet", "default": "The New York Times", "hint": "target publication"},
                {"name": "topic", "default": "", "hint": "the topic of the op-ed"},
                {"name": "hook", "default": "", "hint": "why this, why now?"},
                {"name": "author_bio", "default": "a senior fellow at CATO", "hint": "short bio line"},
                {"name": "word_count", "default": "900", "hint": "target length"},
            ],
        },
        "sparkline": [1, 2, 2, 3, 4, 3, 5, 6, 7, 5, 8, 9],
        "featured": False,
    },
    # 22 ─ embargo-tracker
    {
        "slug": "embargo-tracker",
        "name": "embargo-tracker",
        "title": "Embargo Tracker",
        "summary": (
            "Workflow doc + script combo for managing pre-publication embargoes — who has the draft,"
            " when can they publish, who needs to be notified."
        ),
        "description_markdown": (
            "# Embargo Tracker Workflow\n"
            "\n"
            "Step-by-step on managing embargoes for publications going to press partners."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.WORKFLOW,
        "tags": ["comms", "embargo", "workflow"],
        "author_handle": "jpark",
        "version": "2.0",
        "license": "Internal",
        "language": ["Markdown"],
        "github": "cato-org/handbook",
        "source": SourceKind.GITHUB,
        "size": "1 doc · 12 KB",
        "install": {
            "url": "https://handbook.cato.internal/workflows/embargo-tracker",
        },
        "sparkline": [1, 1, 2, 1, 3, 2, 4, 3, 4, 3, 5, 4],
        "featured": False,
    },
    # 23 ─ speech-prep-skill
    {
        "slug": "speech-prep-skill",
        "name": "speech-prep-skill",
        "title": "Speech Prep",
        "summary": (
            "Skill that prepares a 20-minute speech from a draft paper — outline, talking points,"
            " anticipated Q&A, and a one-page handout."
        ),
        "description_markdown": (
            "# Speech Prep\n"
            "\n"
            "Turns a draft paper into a complete speech prep packet."
        ),
        "category": Category.CLAUDE_CODE,
        "type": AssetType.SKILL,
        "tags": ["speeches", "comms", "prep"],
        "author_handle": "jpark",
        "version": "0.9.0",
        "license": "MIT",
        "language": ["Markdown"],
        "github": "cato-org/speech-prep",
        "source": SourceKind.GITHUB,
        "size": "1 file · 7 KB",
        "install": {
            "cli": {"cmd": "claude plugin install cato-org/speech-prep"},
            "manual": {
                "path": ".claude/skills/speech-prep.md",
                "steps": [
                    "Download speech-prep.md.",
                    "Place in .claude/skills/.",
                    "Invoke with a paper file as input.",
                ],
            },
        },
        "sparkline": [1, 1, 2, 2, 3, 2, 4, 3, 4, 3, 5, 4],
        "featured": False,
    },
    # 24 ─ legislative-tracker
    {
        "slug": "legislative-tracker",
        "name": "legislative-tracker",
        "title": "Legislative Tracker",
        "summary": (
            "Internal web app tracking federal bills CATO has positions on."
            " Status, scheduled votes, lobbyist comments, and historical analogs."
        ),
        "description_markdown": (
            "# Legislative Tracker\n"
            "\n"
            "Tracks all federal bills CATO has taken a position on,"
            " with current status and scheduled actions."
        ),
        "category": Category.INTERNAL_TOOL,
        "type": AssetType.WEBAPP,
        "tags": ["legislation", "tracking", "policy"],
        "author_handle": "pmehta",
        "version": "1.3.0",
        "license": "Internal",
        "language": ["TypeScript"],
        "github": "cato-org/legislative-tracker",
        "source": SourceKind.GITHUB,
        "size": "92 files · 580 KB",
        "install": {
            "url": "https://tools.cato.internal/legislative-tracker",
            "source": {"cmd": "git clone https://github.com/cato-org/legislative-tracker"},
        },
        "sparkline": [2, 3, 4, 3, 5, 4, 6, 7, 5, 8, 9, 11],
        "featured": False,
    },
]
# fmt: on


def seed(session: Session) -> None:
    """Idempotently seed users and assets. Safe to call multiple times."""
    by_handle: dict[str, User] = {}
    for spec in AUTHORS:
        existing = session.scalar(select(User).where(User.handle == spec["handle"]))
        if existing is None:
            user = User(
                handle=spec["handle"],
                display_name=spec["display_name"],
                role=spec.get("role", UserRole.PUBLISHER),
                github_id=spec["github_id"],
                github_login=spec["github_login"],
                av=spec["av"],
                color=spec["color"],
                bio=spec["role_label"],
            )
            session.add(user)
            existing = user
        by_handle[spec["handle"]] = existing
    session.flush()

    for spec in ASSETS:
        if session.scalar(select(Asset).where(Asset.slug == spec["slug"])):
            continue
        asset = Asset(
            slug=spec["slug"],
            name=spec["name"],
            title=spec["title"],
            summary=spec["summary"],
            description_markdown=spec["description_markdown"],
            category=spec["category"],
            type=spec["type"],
            tags=spec["tags"],
            author_id=by_handle[spec["author_handle"]].id,
            version=spec["version"],
            license=spec["license"],
            language=spec["language"],
            github=spec.get("github"),
            source=spec["source"],
            size=spec["size"],
            install=spec["install"],
            sparkline=spec["sparkline"],
            featured=spec.get("featured", False),
        )
        session.add(asset)
    session.commit()


if __name__ == "__main__":  # pragma: no cover - operational entry point
    from app.db import session_scope

    with session_scope() as s:
        seed(s)
        print("seeded")
