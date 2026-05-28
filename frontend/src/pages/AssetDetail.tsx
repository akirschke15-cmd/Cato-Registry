import { formatDistanceToNow, parseISO } from "date-fns";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { Cmd, renderMd } from "../components/Cmd";
import { ErrorState } from "../components/ErrorState";
import { Icon } from "../components/Icon";
import { LoadingState } from "../components/LoadingState";
import { TypeMono } from "../components/TypeMono";
import { useToast } from "../components/Toast";
import { CATEGORIES, TYPES } from "../data/lookups";
import type { BackendAsset, Install } from "../data/types";
import { useAsset } from "../lib/queries";

interface DrawerTab {
  key: string;
  label: string;
  render: () => ReactNode;
}

function buildTabs(asset: BackendAsset): DrawerTab[] {
  // The install field comes from the API as a plain object — cast to Install for tab logic.
  const i = asset.install as Install;
  const out: DrawerTab[] = [];
  const t = asset.type;
  const { slug } = asset;

  if (["skill", "subagent", "slash", "hook", "plugin"].includes(t) && i.cli) {
    out.push({
      key: "cli",
      label: "Claude Code CLI",
      render: () => (
        <div>
          <h4>One-line install</h4>
          <p>
            Run this in any terminal where Claude Code is installed. It will register{" "}
            {asset.title} in your global config.
          </p>
          <Cmd cmd={i.cli!.cmd} trackSlug={slug} trackMethod="cli" />
          {i.cli!.note && (
            <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
              {i.cli!.note}
            </p>
          )}
          <h4>Verify it loaded</h4>
          <Cmd cmd={`claude plugin list | grep ${asset.slug}`} />
        </div>
      ),
    });
  }

  if (["skill", "subagent", "slash", "hook", "plugin"].includes(t) && i.manual) {
    out.push({
      key: "manual",
      label: "Manual",
      render: () => (
        <div>
          <h4>Install path</h4>
          <Cmd cmd={i.manual!.path} trackSlug={slug} trackMethod="manual" />
          <h4>Steps</h4>
          <ol>
            {i.manual!.steps.map((s, idx) => (
              <li key={idx}>{s}</li>
            ))}
          </ol>
          <h4>Or download the file(s)</h4>
          <button className="btn btn-primary" style={{ marginTop: 4 }}>
            <Icon name="down" size={14} /> Download files
          </button>
        </div>
      ),
    });
  }

  if (t === "mcp" && i.mcp_json) {
    out.push({
      key: "mcp_json",
      label: "Add to Claude Code",
      render: () => (
        <div>
          <h4>Add to your mcp.json</h4>
          <p>
            Drop the following into{" "}
            <code
              style={{
                fontFamily: "var(--mono)",
                fontSize: 12,
                background: "var(--paper-2)",
                padding: "1px 6px",
                borderRadius: 2,
              }}
            >
              ~/.config/claude/mcp.json
            </code>
            :
          </p>
          <Cmd cmd={i.mcp_json!} block trackSlug={slug} trackMethod="mcp_json" />
          <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
            Replace any placeholder env values before restarting Claude Code.
          </p>
        </div>
      ),
    });
  }

  if (t === "mcp" && i.local) {
    out.push({
      key: "local",
      label: "Local install",
      render: () => (
        <div>
          <h4>Install the server locally</h4>
          <Cmd cmd={i.local!.cmd} trackSlug={slug} trackMethod="local" />
          <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
            Use this when you'd rather pin a local copy than fetch via uvx/npx at every launch.
          </p>
        </div>
      ),
    });
  }

  if ((t === "library" || t === "script") && i.pip) {
    out.push({
      key: "pip",
      label: "Install",
      render: () => (
        <div>
          <h4>{i.pip!.cmd.startsWith("pip") ? "Pip install" : "Install"}</h4>
          <Cmd cmd={i.pip!.cmd} trackSlug={slug} trackMethod="pip" />
          <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
            Available on the CATO internal PyPI mirror. Confirm your pip is configured for it.
          </p>
        </div>
      ),
    });
  }

  if (
    (t === "library" || t === "script" || t === "mcp" || t === "webapp" || t === "dataset") &&
    i.source
  ) {
    out.push({
      key: "source",
      label: "Source",
      render: () => (
        <div>
          <h4>Clone the repository</h4>
          <Cmd cmd={i.source!.cmd} trackSlug={slug} trackMethod="source" />
          <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
            For development, or if you'd rather pin to a specific commit.
          </p>
        </div>
      ),
    });
  }

  if (t === "prompt" && i.prompt_template) {
    out.push({ key: "prompt", label: "Copy prompt", render: () => <PromptTab asset={asset} /> });
  }

  if (t === "webapp" && i.url) {
    out.push({
      key: "open",
      label: "Open app",
      render: () => (
        <div>
          <h4>Internal URL</h4>
          <Cmd cmd={i.url!} trackSlug={slug} trackMethod="open" />
          <p className="muted" style={{ marginTop: 10, fontSize: 13 }}>
            VPN or office network required. Auth via CATO SSO.
          </p>
          <a
            className="btn btn-primary"
            href={i.url!}
            target="_blank"
            rel="noreferrer"
            style={{ marginTop: 12 }}
          >
            Open in new tab <Icon name="arrow" size={14} />
          </a>
        </div>
      ),
    });
  }

  if (t === "workflow" && i.url) {
    out.push({
      key: "open-doc",
      label: "Open doc",
      render: () => (
        <div>
          <h4>Where the doc lives</h4>
          <Cmd cmd={i.url!} trackSlug={slug} trackMethod="open-doc" />
          <a
            className="btn btn-primary"
            href={i.url!}
            target="_blank"
            rel="noreferrer"
            style={{ marginTop: 12 }}
          >
            Open handbook <Icon name="arrow" size={14} />
          </a>
          {i.pdf && (
            <>
              <h4 style={{ marginTop: 24 }}>Or download a PDF</h4>
              <button className="btn btn-ghost">
                <Icon name="down" size={14} /> Download PDF
              </button>
            </>
          )}
        </div>
      ),
    });
  }

  if (t === "dataset" && i.url) {
    out.push({
      key: "s3",
      label: "Download",
      render: () => (
        <div>
          <h4>S3 location</h4>
          <Cmd cmd={i.url!} trackSlug={slug} trackMethod="s3" />
          {i.source && (
            <>
              <h4 style={{ marginTop: 24 }}>Sync locally</h4>
              <Cmd cmd={i.source.cmd} trackSlug={slug} trackMethod="source" />
            </>
          )}
        </div>
      ),
    });
  }

  // Always: GitHub clone tab if repo present and we don't already show source
  if (asset.github && !out.some((tab) => tab.key === "source")) {
    out.push({
      key: "git",
      label: "Git clone",
      render: () => (
        <div>
          <h4>Clone the source</h4>
          <Cmd
            cmd={`git clone https://github.com/${asset.github}.git`}
            trackSlug={slug}
            trackMethod="git"
          />
          <h4>Or download a zip</h4>
          <a
            className="btn btn-ghost"
            href={`https://github.com/${asset.github}/archive/refs/heads/main.zip`}
            target="_blank"
            rel="noreferrer"
          >
            <Icon name="down" size={14} /> Download zip from GitHub
          </a>
        </div>
      ),
    });
  }

  return out;
}

function PromptTab({ asset }: { asset: BackendAsset }) {
  const i = asset.install as Install;
  const tmpl = i.prompt_template || "";
  const vars = i.variables || [];
  const [vals, setVals] = useState<Record<string, string>>(() =>
    Object.fromEntries(vars.map((v) => [v.name, v.default])),
  );
  const filled = tmpl.replace(/\{\{(\w+)\}\}/g, (_, k: string) => vals[k] || `{{${k}}}`);

  return (
    <div>
      <h4>Fill in the template variables</h4>
      <div style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 18 }}>
        {vars.map((v) => (
          <label key={v.name} style={{ display: "block" }}>
            <div
              style={{
                fontFamily: "var(--mono)",
                fontSize: 11,
                letterSpacing: "0.08em",
                textTransform: "uppercase",
                color: "var(--ink-3)",
                marginBottom: 4,
              }}
            >
              {`{{${v.name}}}`}{" "}
              <span style={{ color: "var(--ink-4)", textTransform: "none", letterSpacing: 0 }}>
                · {v.hint}
              </span>
            </div>
            <input
              value={vals[v.name]}
              onChange={(e) => setVals((s) => ({ ...s, [v.name]: e.target.value }))}
              style={{
                width: "100%",
                height: 34,
                padding: "0 10px",
                border: "1px solid var(--line)",
                borderRadius: 2,
                fontFamily: "var(--sans)",
                fontSize: 13,
                background: "var(--paper)",
              }}
            />
          </label>
        ))}
      </div>
      <h4>Rendered prompt</h4>
      <Cmd cmd={filled} block trackSlug={asset.slug} trackMethod="prompt" />
    </div>
  );
}

function InstallDrawer({ asset, onClose }: { asset: BackendAsset; onClose: () => void }) {
  const tabs = useMemo(() => buildTabs(asset), [asset]);
  const [active, setActive] = useState(tabs[0]?.key);
  const push = useToast();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [onClose]);

  const tab = tabs.find((t) => t.key === active);

  return (
    <>
      <div className="drawer-scrim" onClick={onClose} />
      <div className="drawer" role="dialog" aria-modal="true">
        <div className="drawer-head">
          <div className="top">
            <div className="eyebrow">Install · {TYPES[asset.type].label}</div>
            <button className="drawer-close" onClick={onClose} aria-label="Close">
              <Icon name="close" size={14} />
            </button>
          </div>
          <h2>{asset.title}</h2>
          <p className="sub">{asset.summary}</p>
          <div className="tabs">
            {tabs.map((t) => (
              <button
                key={t.key}
                className={`tab ${active === t.key ? "active" : ""}`}
                onClick={() => setActive(t.key)}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>
        <div className="drawer-body">
          {tab && tab.render()}

          <div
            style={{
              marginTop: 32,
              paddingTop: 20,
              borderTop: "1px solid var(--line-2)",
            }}
          >
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                push("Feedback form opens in Phase 2");
              }}
              style={{
                fontSize: 13,
                color: "var(--ink-3)",
                display: "inline-flex",
                alignItems: "center",
                gap: 8,
              }}
            >
              <Icon name="sparkle" size={12} />
              Have you used this? Tell us how it went →
            </a>
          </div>
        </div>
      </div>
    </>
  );
}

export function AssetDetail() {
  const { slug = "" } = useParams<{ slug: string }>();
  const { data: asset, isLoading, isError, error } = useAsset(slug);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const push = useToast();

  if (isLoading) return <LoadingState label="Loading asset…" />;
  if (isError) {
    const msg = error instanceof Error ? error.message : "Unknown error";
    return <ErrorState message={msg} />;
  }
  if (!asset) {
    return (
      <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
        <div className="eyebrow" style={{ marginBottom: 8 }}>
          Not found
        </div>
        <h1 style={{ fontSize: 48, marginBottom: 8 }}>404</h1>
        <p className="muted" style={{ marginBottom: 24 }}>
          There's no asset with the slug "{slug}".
        </p>
        <Link className="btn btn-primary" to="/catalog">
          Back to catalog
        </Link>
      </div>
    );
  }

  const t = TYPES[asset.type];
  const i = asset.install as Install;
  const updatedLabel = formatDistanceToNow(parseISO(asset.updated_at), { addSuffix: true });

  const quickCmd =
    i.cli?.cmd ||
    i.pip?.cmd ||
    i.source?.cmd ||
    i.local?.cmd ||
    i.url ||
    (asset.github ? `git clone https://github.com/${asset.github}.git` : asset.slug);

  const sparkMax = Math.max(...asset.sparkline);
  const trendPct =
    asset.sparkline.length > 1
      ? Math.round(
          (asset.sparkline[asset.sparkline.length - 1] / asset.sparkline[0] - 1) * 100,
        )
      : 0;

  return (
    <div className="container" style={{ marginBottom: 60 }}>
      <div className="detail-shell">
        <main>
          {/* HEAD */}
          <div className="detail-head">
            <div className="breadcrumb">
              <Link to="/catalog">Catalog</Link>
              <span>/</span>
              <Link to={`/catalog?category=${asset.category}`}>
                {CATEGORIES[asset.category].label}
              </Link>
              <span>/</span>
              <Link to={`/catalog?type=${asset.type}`}>{t.label}</Link>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 14 }}>
              <TypeMono type={asset.type} size="lg" />
              <div>
                <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
                  <span className="chip crimson">{CATEGORIES[asset.category].label}</span>
                  <span className="chip">{t.label}</span>
                  <span className="chip">v{asset.version}</span>
                </div>
                <h1>{asset.title}</h1>
              </div>
            </div>
            <p className="summary">
              {asset.ai_summary ? (
                <span>
                  <span aria-hidden="true" style={{ color: "var(--gold-2)", marginRight: 4 }}>
                    ✦
                  </span>
                  {asset.ai_summary}
                </span>
              ) : (
                asset.summary
              )}
            </p>

            <div className="meta-row">
              <span className="author">
                <span className="av" style={{ background: asset.author.color }}>
                  {asset.author.av}
                </span>
                <Link to={`/profile/${asset.author.handle}`} style={{ color: "var(--ink-2)" }}>
                  <strong style={{ color: "var(--ink)" }}>{asset.author.name}</strong> · @
                  {asset.author.handle}
                </Link>
              </span>
              <span style={{ color: "var(--ink-5)" }}>·</span>
              <span>Updated {updatedLabel}</span>
              <span style={{ color: "var(--ink-5)" }}>·</span>
              <span>{asset.size}</span>
              <span style={{ color: "var(--ink-5)" }}>·</span>
              <span>{asset.language.join(" / ")}</span>
            </div>

            <div className="cta-row">
              <button
                className="btn btn-crimson btn-lg"
                onClick={() => setDrawerOpen(true)}
              >
                <Icon name="down" size={14} /> Install
              </button>
              {asset.github && (
                <a
                  className="btn btn-ghost btn-lg"
                  href={`https://github.com/${asset.github}`}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Icon name="github" size={14} /> View on GitHub
                </a>
              )}
              <button
                className="btn btn-ghost btn-lg"
                aria-label="Share"
                title="Copy link"
                onClick={() => {
                  navigator.clipboard.writeText(window.location.href).catch(() => {});
                  push("Link copied to clipboard");
                }}
              >
                <Icon name="share" size={14} />
              </button>
            </div>
          </div>

          {/* README */}
          <article className="md" dangerouslySetInnerHTML={{ __html: renderMd(asset.readme) }} />
        </main>

        {/* SIDEBAR */}
        <aside>
          <div className="side-card">
            <h4>Install at a glance</h4>
            <div className="body">
              <Cmd cmd={quickCmd} trackSlug={asset.slug} trackMethod="quick" />
              <button
                className="btn btn-primary"
                style={{ width: "100%", marginTop: 12, justifyContent: "center" }}
                onClick={() => setDrawerOpen(true)}
              >
                Full install instructions
              </button>
            </div>
          </div>

          <div className="side-card">
            <h4>Metadata</h4>
            <div className="body">
              <div className="meta-grid">
                <div>
                  <div className="k">Version</div>
                  <div className="v">{asset.version}</div>
                </div>
                <div>
                  <div className="k">License</div>
                  <div className="v">{asset.license}</div>
                </div>
                <div>
                  <div className="k">Language</div>
                  <div className="v">{asset.language.join(", ")}</div>
                </div>
                <div>
                  <div className="k">Size</div>
                  <div className="v">{asset.size}</div>
                </div>
                <div>
                  <div className="k">Updated</div>
                  <div className="v">{updatedLabel}</div>
                </div>
                <div>
                  <div className="k">Source</div>
                  <div className="v" style={{ textTransform: "capitalize" }}>
                    {asset.github ? "GitHub" : "Manual"}
                  </div>
                </div>
              </div>
              {asset.github && (
                <a
                  href={`https://github.com/${asset.github}`}
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    display: "block",
                    marginTop: 14,
                    fontSize: 12.5,
                    color: "var(--crimson)",
                    fontFamily: "var(--mono)",
                    wordBreak: "break-all",
                  }}
                >
                  github.com/{asset.github} →
                </a>
              )}
            </div>
          </div>

          <div className="side-card">
            <h4>Adoption · last 30 days</h4>
            <div className="body">
              <div className="adopt">
                <div>
                  <div className="big">{asset.installs30.toLocaleString()}</div>
                  <div className="lbl">Installs · 30d</div>
                </div>
                <div className="spark" aria-hidden="true">
                  {asset.sparkline.map((v, i) => (
                    <span
                      className="bar"
                      key={i}
                      style={{ height: `${Math.max(2, (v / sparkMax) * 32)}px` }}
                    />
                  ))}
                </div>
              </div>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  marginTop: 14,
                  paddingTop: 14,
                  borderTop: "1px solid var(--line-2)",
                }}
              >
                <div>
                  <div style={{ fontFamily: "var(--serif)", fontSize: 20 }}>
                    {asset.installsAll.toLocaleString()}
                  </div>
                  <div className="lbl">All-time</div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div
                    style={{
                      fontFamily: "var(--serif)",
                      fontSize: 20,
                      color: "oklch(0.55 0.12 145)",
                    }}
                  >
                    ↑ {trendPct}%
                  </div>
                  <div className="lbl">12-wk trend</div>
                </div>
              </div>
            </div>
          </div>

          <div className="side-card">
            <h4>Tags</h4>
            <div className="body" style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
              {asset.tags.map((tg) => (
                <Link key={tg} className="tag" to={`/catalog?tag=${tg}`}>
                  {tg}
                </Link>
              ))}
            </div>
          </div>
        </aside>
      </div>

      {drawerOpen && <InstallDrawer asset={asset} onClose={() => setDrawerOpen(false)} />}
    </div>
  );
}
