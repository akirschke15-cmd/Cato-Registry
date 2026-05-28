# CATO Internal Asset Registry — UI Design Spec

**Audience for this document:** a designer (human or AI) producing the visual interface. This spec describes *what* needs to be on each surface and *how it behaves*, not how it should look. Choose typography, color, spacing, iconography, density, and motion at your discretion — the design system is yours to invent. Maintain consistency across surfaces.

**Project codename:** CATO Asset Registry (internal). Public-facing name TBD.

**One-line product description:** An internal "app store" plus visibility dashboard for everything the CATO Institute's staff has built — Claude Code skills, subagents, MCP servers, slash commands, hooks, plus broader internal tools (scripts, libraries, prompt templates, small web apps).

---

## 1. Product goals

The registry serves two distinct jobs for two overlapping audiences:

1. **Discovery & install** (for any CATO staffer): "I need to do X — has someone already built something I can use? Show me, and give me the command to install it." Anonymous browse, anonymous install.
2. **Leadership visibility** (for the Senior Director of Applied AI Products, his peers, and team leads): "What is my team shipping? Who's contributing? What's getting adopted? Where are the gaps?" Login required.

These are not separate apps — they share a catalog and a brand. They are different views into the same data.

---

## 2. Asset taxonomy

The registry catalogs two top-level kinds of assets, distinguished by a `category` field. The UI must make the distinction obvious without being heavy-handed.

### 2.1 Claude Code assets
Sub-types (the `type` field):
- **Skill** — a `.md` file with frontmatter; invoked by name inside Claude Code
- **Subagent** — an `.md` file in `.claude/agents/`; a specialized worker
- **MCP server** — a Model Context Protocol server (Python or TypeScript); plugs new tools into Claude
- **Slash command** — a custom `/command` defined in `.claude/commands/`
- **Hook** — an automation that fires on Claude Code events (session start, post-tool-use, etc.)
- **Plugin / bundle** — a `.claude-plugin/` package combining several of the above

### 2.2 Internal tools
Sub-types:
- **Script** — single-file utility (Python, Bash, PowerShell, Node)
- **Library / package** — a reusable code module
- **Web app** — a small internal app with its own URL
- **Prompt template** — a parameterized prompt for direct use (Claude, ChatGPT, etc.) — not a CC skill
- **Workflow / SOP** — a documented process; the "asset" is the doc itself
- **Dataset / reference** — a curated data resource

Every asset has exactly one `category` and one `type`. Filters in the catalog should let users filter by either independently.

---

## 3. User roles

| Role | Can do | How they're identified |
|------|--------|------------------------|
| **Anonymous visitor** | Browse, search, view detail pages, copy install commands, view leadership dashboard *summary* only | No login |
| **Publisher** | Everything above, plus create/edit/delete their own assets, view their own profile | GitHub OAuth (CATO SSO in a later phase) |
| **Admin** | Everything above, plus moderate any asset, view full leadership dashboard, manage tags/taxonomy, see audit log | Same login, role flag in DB |

The UI should not gate browsing behind login at any point. The only login wall is on `/publish`, `/my-assets`, `/dashboard`, and `/admin`.

---

## 4. Information architecture (sitemap)

```
/                       Home (catalog landing + featured + recent)
/catalog                Full catalog with search & filters
/asset/{slug}           Asset detail page
/asset/{slug}/edit      Edit page (publisher/admin only)
/publish                New asset form (publisher only)
/my-assets              List of assets the current user has published
/profile/{handle}       Public profile page for a publisher
/tag/{tag}              Catalog pre-filtered by tag
/category/{cat}/{type}  Catalog pre-filtered by category and/or type
/chat                   Registry Agent (Phase 2 — see §10)
/dashboard              Leadership dashboard (login required)
/admin                  Admin / moderation tools (admin only)
/login                  Login (GitHub OAuth button + later: CATO SSO)
/404, /500, /offline    Error pages
```

---

## 5. Global UI elements

### 5.1 Top navigation bar (every page)
Visible regions, left to right:
- **Logo / wordmark** → links to `/`
- **Primary nav links:** *Browse*, *Publish*, *Dashboard* (the *Dashboard* link is visible to everyone but the page itself requires login)
- **Global search bar** — always present in the header, sticky on scroll. Submits to `/catalog?q=...`. Includes a small icon hinting at AI/semantic search in Phase 2 (e.g. a sparkle icon next to the magnifier).
- **Auth state:**
  - Logged out: a *Sign in* button
  - Logged in: avatar + name with a dropdown (My Assets, Profile, Sign out)

The header should not be heavy — registries live or die by quick scanning, so chrome should stay restrained.

### 5.2 Footer (every page)
- Project tagline / mission one-liner
- Links: *About this registry*, *How to publish*, *Style guide*, *Report an issue*
- Build version + last-deployed timestamp (small, subtle)

### 5.3 Toasts
Bottom-right toast region for confirmations (asset published, command copied, login successful, error retrieving data).

### 5.4 Modals / drawers
- **Install instructions drawer** opens from the asset detail page (see §6.3). Slide-in from right, dismissable with Esc or backdrop click.
- **Confirm-destructive modal** for delete-asset actions.

### 5.5 Empty, loading, error states
For every list, table, and content region in this spec, design corresponding states:
- **Loading** — skeleton shapes preferred over spinners for list/grid views; spinners acceptable for buttons in-flight
- **Empty** — short copy + a relevant call to action (e.g. on `/my-assets` empty: "You haven't published anything yet. → *Publish your first asset*")
- **Error** — short copy + retry button; never raw stack traces

---

## 6. Page specs

### 6.1 Home (`/`)

**Purpose:** Welcome and seed discovery. First-time visitor should understand what the registry is in under 5 seconds and have a clear next action.

**Layout (top to bottom):**

1. **Hero block** — short product description, primary search bar (large, prominent — duplicate of the header search, but visually emphasized here), and two buttons: *Browse everything* and *Publish an asset*.
2. **Stats strip** — small inline metrics row: *N assets · M publishers · K installs this month*. Numbers should feel alive but not gamified; restrained.
3. **Featured this week** — horizontal scroll or grid of 3–6 hand-picked or AI-surfaced asset cards (see §7.1 Asset Card). "Featured" determined by admin or — in Phase 2 — by the Registry Agent's quality+freshness ranking.
4. **Recently published** — last 8 published assets in a grid.
5. **Browse by category** — two large blocks side by side: *Claude Code assets* and *Internal tools*. Each block lists its sub-types as chips, each chip linking to a filtered catalog view.
6. **Top contributors** — a small row of avatars + handles of the top 6 publishers (by asset count or adoption — show both as a hover tooltip).
7. **Footer.**

### 6.2 Catalog (`/catalog`)

**Purpose:** Hardcore browse + search + filter. This is where users go when they know roughly what they want.

**Layout:**

- **Filter sidebar (left, sticky on scroll, collapsible on mobile):**
  - **Search refinement** — secondary search box for refining within the current result set; shows the query that's currently applied as a removable chip
  - **Category** — radio: *All / Claude Code / Internal tools*
  - **Type** — multi-select checklist; the visible types depend on the chosen category
  - **Tags** — chip cloud of the 20 most-used tags, with a "show all" expander
  - **Author** — searchable dropdown
  - **Sort by** — *Relevance / Newest / Most installed / Recently updated / Best quality (Phase 2)*
  - **Reset filters** button at the bottom of the sidebar
- **Results region (main):**
  - **Result count + active filter chips** at the top (e.g. "37 results · Category: Claude Code × · Tag: research ×")
  - **Toggle: grid view / list view**
  - **Asset cards** — grid is 2–3 columns depending on viewport; list view is denser, one row per asset
  - **Pagination** — load-more button preferred over numbered pages
- **Empty state:** "No assets match those filters. Try removing some, or [Publish one yourself]."

### 6.3 Asset detail (`/asset/{slug}`)

**Purpose:** Convince the visitor this asset is right for them, and let them install it in two clicks.

**Layout (two-column on desktop, stacked on mobile):**

**Main column (left, ~65% width):**
1. **Header block** — asset name (large), one-line AI-generated summary in muted secondary text, category/type chips, primary tags, author byline with avatar.
2. **Primary CTA row** — large *Install* button (opens install drawer §6.3.1), secondary *View source on GitHub* link (if GitHub-backed), small "share" / "copy link" icon button.
3. **README rendering** — full Markdown render of the README pulled from GitHub or pasted into the manual entry form. Code blocks, headings, lists, images, embedded mermaid diagrams should all render properly.
4. **Examples / screenshots** (if provided) — gallery of screenshots or code examples.

**Sidebar (right, ~35% width, sticky on scroll):**
- **Metadata card:**
  - Version, last updated, license, language(s)
  - Asset size (lines of code, or file count)
  - GitHub repo link (if applicable)
  - Documentation URL (if external)
- **Install at a glance** — quick-copy command in a monospace block; full instructions behind the *Install* button
- **Dependencies** — if the asset declares dependencies (other registry assets, npm/pip packages, MCP servers, etc.), list them as chips
- **Adoption** — stats: install count (last 30 days), unique installers, install trend sparkline
- **Tags** — full tag list, each tag is a link to `/tag/{tag}`
- **Related assets** — 3–5 cards (Phase 1: same-tag heuristic; Phase 2: vector similarity from Registry Agent)
- **Quality signals (Phase 2)** — small badge row: *Documentation: good / Security: scanned / Tested: yes / Last touched: recent*. Hover for explanations.

#### 6.3.1 Install drawer (slides in from the right)
Drawer contents depend on the asset type. The drawer has **tabs at the top** for each install method that applies:

- **For a GitHub repo (any type that lives in a repo):**
  - Tab: *Git clone* — `git clone <url>` with copy button
  - Tab: *Download zip* — link to the GitHub zip
- **For a Claude Code skill, subagent, slash command, hook, plugin:**
  - Tab: *Claude Code CLI* — `claude plugin install <name>` (or skill-specific equivalent) with copy button
  - Tab: *Manual* — instructions for copying the file(s) into `.claude/skills/` (or appropriate dir) with a one-click "Download files" button
- **For an MCP server:**
  - Tab: *Add to Claude Code* — JSON snippet for the user's `mcp.json` with copy button
  - Tab: *Local install* — `pip install` / `npm install` command
- **For a Python package or script:**
  - Tab: *Install* — `pip install` or `curl | bash` style command
  - Tab: *Source* — git clone
- **For a prompt template:**
  - Tab: *Copy prompt* — large monospace block with the templated prompt, copy button, plus a fillable form for any template variables
- **For a workflow / SOP:**
  - Tab: *Open doc* — link out to wherever the doc lives, plus a *Download as PDF* if the registry has rendered one

Below the tabs, always show a "Have you used this? Tell us how it went" feedback link (Phase 2 — opens a small feedback form).

### 6.4 Publish new asset (`/publish`) — login required

**Purpose:** Get a new asset into the registry with the least friction possible, while still capturing enough metadata to make it discoverable.

**Layout — single-column form with sections:**

1. **Choose source** — radio: *GitHub repo* / *Manual entry*. The form below changes based on this choice.
2. **GitHub flow:**
   - Paste GitHub URL field → backend fetches repo and prefills name, description, README, language, last-updated, license, etc.
   - User can edit any auto-filled value
3. **Manual flow:**
   - Name (required), short description (required, ~140 chars), README/long description (markdown editor with preview)
   - Optional external links (docs URL, demo URL, related repo)
   - File upload (optional) — drop a zip or individual files
4. **Categorize** (always shown):
   - Category — radio: *Claude Code asset / Internal tool*
   - Type — dropdown filtered by category choice
   - Tags — combobox with autocomplete from existing tags; allow creating new ones
5. **Install details** — text area for install instructions, or fields specific to the type (e.g. for MCP server: the mcp.json snippet)
6. **Visibility** — radio: *Visible to everyone at CATO / Private to me* (Phase 2 — for v1 everything is org-visible)
7. **Preview** button — show what the asset detail page will look like before submitting
8. **Publish** button (primary) + *Save as draft* (secondary)

**Inline validation** on every field. Submitting takes the user to the freshly published detail page with a success toast.

### 6.5 My assets (`/my-assets`) — login required

**Purpose:** A working surface for publishers to see and manage what they've put up.

**Layout:**
- Header: avatar + name + "You've published N assets · M total installs"
- **Tabs:** *Published* / *Drafts* / *Archived*
- **Asset list** — table or list view of the user's own assets with columns: name, type, last updated, installs (last 30d), status (published/draft/archived). Each row has an actions menu: *Edit*, *Archive/Unarchive*, *Delete*.
- Empty state: "You haven't published anything yet — [Publish your first asset]."

### 6.6 Edit asset (`/asset/{slug}/edit`)

Same layout as `/publish` but pre-filled. Adds:
- A *Re-sync from GitHub* button at the top (for GitHub-sourced assets) that pulls fresh metadata.
- A *Delete asset* button at the bottom that triggers the confirm-destructive modal.
- A small audit-trail card showing the asset's edit history.

### 6.7 Author profile (`/profile/{handle}`)

**Purpose:** Show what a particular CATO staffer has built. Public, anonymous-visible.

**Layout:**
- **Profile header** — avatar (large), display name, handle, role/title (pulled from GitHub bio or SSO directory), short bio, links (GitHub, email-if-public).
- **Stats strip** — *N assets published · M total installs · K avg quality (Phase 2)*
- **Grid of their assets** — same asset card component as the catalog, filterable by type.
- **Activity timeline** (right column on desktop) — recent publishes, updates, and milestone moments (first asset, 100 installs, etc.)

### 6.8 Leadership dashboard (`/dashboard`) — login required

**Purpose:** Give Alex and other leadership a single pane to see what their teams are shipping, who's contributing, and what's getting adopted. This page should feel substantive and trustworthy — closer to a Mixpanel/Linear analytics view than a marketing page.

**Layout — multi-section, vertical scroll:**

1. **Top metrics row** — 4–6 stat cards:
   - Total assets in registry (with delta vs last 30 days)
   - New assets this week
   - Active publishers this month
   - Total installs this month (with sparkline)
   - Average asset quality (Phase 2)
   - Open submissions awaiting review (admin only)
2. **Activity feed** — chronological list of significant events: "Sarah published *policy-brief-skill*", "Mike's *fact-checker-agent* hit 50 installs", "New tag *campaign-finance* introduced". Group by day. Each row is clickable to the relevant asset/profile.
3. **Publishing velocity chart** — stacked bar chart, last 12 weeks, x-axis = week, y-axis = asset count, stacked by category (Claude Code vs Internal tools). Toggle to view by type.
4. **Top contributors table** — sortable, columns: avatar, name, assets published, total installs, last published. Click row to open their profile.
5. **Most-installed assets table** — sortable, columns: asset, type, installs (last 30d), trend sparkline, author. Click row to open the asset.
6. **Coverage map** — a section that visualizes which `type` and `tag` combinations have content vs which don't. Helps leadership spot gaps. Treat this visually however makes sense — could be a heatmap, a tag cloud sized by asset count, a treemap, etc. The point is: at a glance, see where the team is investing.
7. **AI-generated weekly digest (Phase 2)** — a short paragraph synthesized by the Registry Agent: "This week the team shipped 4 new assets, with growth concentrated in research tooling. *fact-checker-agent* saw a 40% jump in installs. Worth noting: no new assets in the comms tools area for 6 weeks."

**Filters at the top:** time range (7d / 30d / 90d / all-time), team (if team tagging exists), category.

### 6.9 Admin / moderation (`/admin`) — admin only

**Purpose:** Maintenance surface for admins. Not user-facing in the normal sense.

**Sections:**
- Submissions queue (if pre-publish review is enabled)
- Tag management (rename, merge, deprecate)
- Reported assets queue
- User management (promote to admin, deactivate)
- Audit log (every publish/edit/delete with timestamp + actor)

### 6.10 Registry Agent / chat (`/chat`) — Phase 2

**Purpose:** Conversational discovery. The user asks Claude what they need; the agent surfaces and explains relevant assets.

**Layout:**
- **Left:** standard chat conversation UI. Big text input pinned to the bottom. Assistant messages can render asset cards inline as rich attachments (compact version of the standard asset card).
- **Right (optional, collapsible):** a "shortlist" panel where the user can pin assets the agent surfaced, to compare side-by-side.
- **Suggested prompts** below the input on a fresh session, e.g.:
  - *"What's good for drafting a policy brief?"*
  - *"Show me everything my team shipped this month"*
  - *"I need to clean up CSV data — any tools?"*
  - *"What should I build next that the team doesn't have?"*
- **Conversation history** in a sidebar drawer (collapsible).

### 6.11 Login (`/login`)

Minimal. A centered card with:
- Product wordmark
- One-line description
- *Sign in with GitHub* button (primary)
- Placeholder for *Sign in with CATO SSO* (added later)
- Footer link: *Why sign in?* → explainer page

### 6.12 404, 500, offline

Standard friendly error pages with a clear way back to `/` and a search shortcut.

---

## 7. Reusable components

These appear in multiple places — the design system should define them once.

### 7.1 Asset card

The most-used component in the app. Three variants by density:

- **Standard card** (catalog grid, home featured):
  - Top: small icon representing the type, plus type+category chips
  - Title (large), one-line summary (truncated to 2 lines)
  - Author byline (small avatar + handle)
  - Tags (up to 3, with +N more)
  - Stats footer: install count, last updated relative time
- **Compact list row** (catalog list view, my-assets table):
  - One-line layout: type icon · name · summary · author · last updated · install count · actions menu
- **Inline chat card** (Registry Agent attachments):
  - Even more compact: type icon · name · 1-line summary · *View* / *Install* buttons

Hover state should subtly elevate or outline; click navigates to detail page.

### 7.2 Tag chip
Small, clickable. Visual weight: medium for active tag in filter, light for navigational tags on detail page. Hover shows asset count for that tag.

### 7.3 Type icon
A small visual marker for each asset type (skill, agent, MCP, script, library, etc.). The designer picks the visual language — could be glyphs, two-letter monograms, or a custom icon set.

### 7.4 Install command block
Monospace text on a contrasting background, with a *Copy* button. Click animates the button to "Copied" briefly. Wraps cleanly on narrow viewports.

### 7.5 AI summary callout
A subtly distinct visual treatment for AI-generated text (summaries, recommendations, dashboard digest) so users always know what's machine-written vs human-written. A small "✦ AI summary" label or similar.

### 7.6 Stat card
Used in dashboard top row and home stats strip. Big number, small label, optional delta indicator with up/down arrow and percentage, optional sparkline.

### 7.7 Activity feed item
Avatar · actor name · action verb · target (linked) · relative timestamp. Use across dashboard, profile, and notifications.

### 7.8 Search bar
Two contexts: header (compact) and hero (large). Both should hint at AI/semantic capability (Phase 2) without overpromising. Show recent searches on focus when logged in.

### 7.9 Quality badge (Phase 2)
A compact visual indicator on asset cards and detail pages. Should communicate at a glance whether the asset is documented, tested, recently touched, and security-scanned.

---

## 8. Data shapes (what the UI needs to render)

The backend will provide objects roughly shaped like this. Designers should know the fields exist; treat them as truth when laying out pages.

### Asset
```
id, slug, name, summary (string), ai_summary (string, nullable),
description_markdown (string),
category ("claude_code" | "internal_tool"),
type (enum, see §2),
tags (string[]),
author { id, handle, display_name, avatar_url, role },
source ("github" | "manual"),
github_url (nullable),
download_url (nullable),
install_methods (array of { method, instructions, command }),
version, license, language (string[]),
created_at, updated_at, last_synced_at (nullable),
install_count_30d, install_count_all_time,
quality_signals (Phase 2: { documentation, tested, security_scanned, freshness }),
dependencies (Asset[]),
related (Asset[])
```

### User / publisher
```
id, handle, display_name, avatar_url, bio, role ("publisher" | "admin"),
assets_published_count, total_installs, joined_at, links { github, email_public }
```

### Activity event (for dashboard + profile feeds)
```
id, type ("publish" | "update" | "milestone" | "delete"),
actor (User), target (Asset), description, occurred_at
```

### Dashboard metric
```
key, label, value, delta_pct, sparkline (number[]), time_range
```

---

## 9. Responsive behavior

- **Desktop (≥1024px):** all multi-column layouts as described.
- **Tablet (640–1023px):** sidebars collapse to top of page or to a hideable drawer.
- **Mobile (<640px):** single column. Header search collapses behind an icon. Filter sidebar becomes a full-screen filter modal.

Touch targets ≥44px. Tables should be horizontally scrollable on mobile, not crammed.

---

## 10. Phase split (so the designer knows what's MVP vs later)

**Phase 1 (MVP, ~3 weeks) — required surfaces:**
- 6.1 Home
- 6.2 Catalog
- 6.3 Asset detail (without quality signals and AI summary — those are Phase 2)
- 6.3.1 Install drawer
- 6.4 Publish
- 6.5 My assets
- 6.6 Edit asset
- 6.7 Author profile
- 6.8 Leadership dashboard (without AI-generated digest and quality-based filters)
- 6.11 Login
- 6.12 Error pages
- All §5 globals and §7 reusable components (except 7.5 AI summary callout and 7.9 quality badge)

**Phase 2 (~4–6 weeks after MVP) — added surfaces:**
- 6.10 Registry Agent chat (`/chat`)
- AI summary on asset detail and asset card
- Quality badges and quality-based filters
- Weekly AI digest on dashboard
- Vector-similarity-based "related assets"
- Private/team visibility controls
- 7.5 AI summary callout component, 7.9 quality badge component

The design system should be built once, in Phase 1, with the Phase 2 components designed at the same time so visual cohesion is maintained when they ship.

---

## 11. Functional priorities (not visual prescriptions — visual choices are the designer's)

These are the *jobs* the design needs to do well. How to express them visually is the designer's call.

- **Internal tool, not a marketing site.** The user is a CATO staffer trying to get work done, not a customer being sold to. Optimize for getting them to the right asset and its install command quickly.
- **Catalog density matters.** Users will scan dozens of assets per session. The asset card and list views need to convey enough info to triage without clicking through every time.
- **Code is content.** Install commands, snippets, READMEs, and JSON config blocks appear on most pages. Treat code rendering as a first-class display surface, not an afterthought.
- **AI-generated content is distinguishable.** When the Registry Agent generates a summary, recommendation, or digest, the user should always be able to tell it's machine-written. Express this however you like, but the affordance must exist.
- **Audience context.** Primary users are CATO Institute staff: policy researchers, analysts, communications, and software/AI developers. They are professional knowledge workers in a think-tank environment. Use this audience to inform visual choices.

---

## 12. Out of scope for the designer

These are backend / non-visual concerns. Mentioned only so the designer doesn't worry about them:

- Authentication mechanics (GitHub OAuth flow, session handling)
- GitHub repo polling and sync
- AI prompt design for summarization, tagging, chat
- Vector embedding strategy and storage
- Database schema (the §8 shapes are sufficient context)
- Deployment (AWS)
- Rate limiting, caching, observability

---

## 13. Deliverables expected from the designer

When you (the designer) are done, the artifacts should be sufficient for a frontend engineer to implement Phase 1 without further design questions:

1. A design system: color tokens, typography scale, spacing scale, iconography, motion principles.
2. High-fidelity layouts for every Phase 1 surface listed in §10, at desktop and mobile sizes.
3. Component library: every reusable component in §7 with default, hover, active, focus, disabled, loading, and error states.
4. Empty / loading / error states for every list, table, and content region.
5. A short style guide page (`/style-guide` or similar) inside the app itself, so future contributors can see the design system in use.
