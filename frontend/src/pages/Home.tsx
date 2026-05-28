import { useRef, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AssetCard } from "../components/AssetCard";
import { ErrorState } from "../components/ErrorState";
import { Icon } from "../components/Icon";
import { LoadingState } from "../components/LoadingState";
import { TypeMono } from "../components/TypeMono";
import { TYPES } from "../data/lookups";
import type { AssetType, BackendAssetSummary } from "../data/types";
import { useAssets, useHomeStats } from "../lib/queries";

export function Home() {
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    const q = (inputRef.current?.value || "").trim();
    navigate("/catalog" + (q ? `?q=${encodeURIComponent(q)}` : ""));
  };

  const { data: stats, isLoading: statsLoading, isError: statsError, error: statsErr } = useHomeStats();
  // Fetch all assets (up to 100) to compute per-type counts for browse blocks
  const { data: allAssetsPage } = useAssets({ limit: 100 });
  const allAssets = allAssetsPage?.items ?? [];

  const ccTypes: AssetType[] = ["skill", "subagent", "mcp", "slash", "hook", "plugin"];
  const itTypes: AssetType[] = ["script", "library", "webapp", "prompt", "workflow", "dataset"];

  const countBy = (filter: (a: BackendAssetSummary) => boolean): number =>
    allAssets.filter(filter).length;

  if (statsLoading) return <LoadingState label="Loading registry overview…" />;
  if (statsError) {
    const msg = statsErr instanceof Error ? statsErr.message : "Unknown error";
    return <ErrorState message={msg} />;
  }

  const featured = stats?.featured ?? [];
  const recent = stats?.recent ?? [];
  const totals = stats?.totals;
  const topContributors = stats?.top_contributors ?? [];

  return (
    <div>
      {/* HERO */}
      <section className="hero">
        <div className="container">
          <div className="badge-row">
            <span className="ver-badge">Live · v0.7.3</span>
            <span className="eyebrow">CATO Institute · Applied AI Products</span>
          </div>
          <h1>
            Everything <em>built</em> at CATO,
            <br />
            in one searchable record.
          </h1>
          <p className="lede">
            Skills, agents, MCP servers, scripts, libraries, and prompts shipped by your colleagues
            — with the install command one click away.
          </p>
          <form className="hero-search" onSubmit={onSubmit}>
            <span className="mag">
              <Icon name="search" size={18} />
            </span>
            <input
              ref={inputRef}
              placeholder="Search by name, capability, or paste a GitHub URL…"
              autoFocus
            />
            <button className="submit" type="submit">
              Search
            </button>
          </form>
          <div className="quick-row">
            <span className="q-label">Try:</span>
            <Link to="/catalog?q=policy%20brief" className="chip">
              policy brief
            </Link>
            <Link to="/catalog?q=fact%20check" className="chip">
              fact check
            </Link>
            <Link to="/catalog?q=mcp" className="chip">
              mcp server
            </Link>
            <Link to="/catalog?q=fec" className="chip">
              campaign finance
            </Link>
            <Link to="/catalog?q=clean%20csv" className="chip">
              clean a csv
            </Link>
          </div>
        </div>
      </section>

      {/* STATS */}
      <div className="container" style={{ marginTop: 48 }}>
        <div className="stat-strip">
          <div className="stat">
            <div className="num">{totals?.assets ?? "—"}</div>
            <div className="label">Assets in registry</div>
            <div className="delta">↑ 4 this week</div>
          </div>
          <div className="stat">
            <div className="num">{totals?.publishers ?? "—"}</div>
            <div className="label">Active publishers</div>
            <div className="delta">↑ 2 this month</div>
          </div>
          <div className="stat">
            <div className="num">{totals?.installs30?.toLocaleString() ?? "—"}</div>
            <div className="label">Installs · last 30 days</div>
            <div className="delta">↑ 18% vs prior period</div>
          </div>
          <div className="stat">
            <div className="num">{totals?.tag_count ?? "—"}</div>
            <div className="label">Active tags</div>
            <div className="delta muted">12 most-used shown below</div>
          </div>
        </div>
      </div>

      {/* FEATURED */}
      <div className="container">
        <div className="section-head">
          <div>
            <div className="sub">Featured this week</div>
            <h2>Hand-picked by editors</h2>
          </div>
          <Link className="more" to="/catalog?sort=newest">
            See all featured <Icon name="arrow" />
          </Link>
        </div>
        <div className="grid-cards">
          {featured.map((a) => (
            <AssetCard key={a.slug} asset={a} />
          ))}
        </div>
      </div>

      {/* BROWSE BY CATEGORY */}
      <div className="container">
        <div className="section-head">
          <div>
            <div className="sub">Browse by category</div>
            <h2>What are you looking for?</h2>
          </div>
        </div>
        <div className="browse-blocks">
          <div className="browse-block">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <span
                style={{ display: "inline-block", width: 6, height: 24, background: "var(--crimson)" }}
              />
              <span className="eyebrow" style={{ color: "var(--crimson)" }}>
                Claude Code
              </span>
            </div>
            <h3>Extensions for Claude Code</h3>
            <p className="desc">
              Skills, subagents, MCP servers, slash commands, hooks, and plugin bundles that change
              what Claude Code can do.
            </p>
            <div className="type-chips">
              {ccTypes.map((t) => (
                <Link key={t} className="type-chip" to={`/catalog?type=${t}`}>
                  <TypeMono type={t} size="sm" />
                  {TYPES[t].label}
                  <span className="n">{countBy((a) => a.type === t)}</span>
                </Link>
              ))}
            </div>
          </div>
          <div className="browse-block">
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
              <span
                style={{ display: "inline-block", width: 6, height: 24, background: "var(--gold-2)" }}
              />
              <span className="eyebrow" style={{ color: "var(--gold-2)" }}>
                Internal Tools
              </span>
            </div>
            <h3>Everything else we've built</h3>
            <p className="desc">
              Scripts, libraries, internal web apps, prompt templates, documented workflows, and
              curated datasets.
            </p>
            <div className="type-chips">
              {itTypes.map((t) => (
                <Link key={t} className="type-chip" to={`/catalog?type=${t}`}>
                  <TypeMono type={t} size="sm" />
                  {TYPES[t].label}
                  <span className="n">{countBy((a) => a.type === t)}</span>
                </Link>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* RECENTLY PUBLISHED */}
      <div className="container">
        <div className="section-head">
          <div>
            <div className="sub">Recently published</div>
            <h2>What's new</h2>
          </div>
          <Link className="more" to="/catalog?sort=newest">
            Browse all <Icon name="arrow" />
          </Link>
        </div>
        <div className="grid-cards">
          {recent.map((a) => (
            <AssetCard key={a.slug} asset={a} />
          ))}
        </div>
      </div>

      {/* TOP CONTRIBUTORS */}
      <div className="container">
        <div className="section-head">
          <div>
            <div className="sub">Top contributors</div>
            <h2>The people shipping</h2>
          </div>
        </div>
        <div className="contrib-row">
          {topContributors.map(({ author, asset_count, installs_all }) => (
            <Link
              key={author.handle}
              className="contrib"
              to={`/profile/${author.handle}`}
              title={`${asset_count} assets · ${installs_all.toLocaleString()} installs`}
            >
              <span className="av-lg" style={{ background: author.color }}>
                {author.av}
              </span>
              <div className="name">{author.name}</div>
              <div className="role">{author.role}</div>
              <div className="ct">
                {asset_count} {asset_count === 1 ? "asset" : "assets"} ·{" "}
                {installs_all.toLocaleString()} installs
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
