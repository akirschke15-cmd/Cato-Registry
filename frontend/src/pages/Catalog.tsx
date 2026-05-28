import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AssetCard } from "../components/AssetCard";
import { AssetRow } from "../components/AssetRow";
import { ErrorState } from "../components/ErrorState";
import { Icon } from "../components/Icon";
import { LoadingState } from "../components/LoadingState";
import { CATEGORIES, TYPES } from "../data/lookups";
import type { AssetType, Category } from "../data/types";
import { useAssets, useAuthors, useTopTags } from "../lib/queries";

type CategoryFilter = "all" | Category;
type SortKey = "relevance" | "newest" | "installs" | "updated";

export function Catalog() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const initialQ = searchParams.get("q") || "";
  const initialType = (searchParams.get("type") || "") as AssetType | "";
  const initialTag = searchParams.get("tag") || "";
  const initialSort = (searchParams.get("sort") as SortKey) || "relevance";

  const [q, setQ] = useState(initialQ);
  const [refine, setRefine] = useState("");
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [types, setTypes] = useState<Set<AssetType>>(
    () => new Set<AssetType>(initialType ? [initialType] : []),
  );
  const [tags, setTags] = useState<Set<string>>(
    () => new Set<string>(initialTag ? [initialTag] : []),
  );
  const [author, setAuthor] = useState("");
  const [sort, setSort] = useState<SortKey>(initialSort);
  const [view, setView] = useState<"grid" | "list">("grid");
  const [showAllTags, setShowAllTags] = useState(false);

  useEffect(() => {
    setQ(initialQ);
    setTypes(new Set<AssetType>(initialType ? [initialType] : []));
    setTags(new Set<string>(initialTag ? [initialTag] : []));
    setSort(initialSort);
  }, [initialQ, initialType, initialTag, initialSort]);

  // Merge q + refine into one search string for the API
  const combinedQ = [q, refine].filter(Boolean).join(" ").trim() || undefined;

  const { data: resultsPage, isLoading, isError, error } = useAssets({
    q: combinedQ,
    type: types.size ? [...types] : undefined,
    tag: tags.size ? [...tags] : undefined,
    category: category !== "all" ? category : undefined,
    author: author || undefined,
    sort: sort !== "relevance" ? sort : undefined,
    limit: 100,
    offset: 0,
  });

  // Separate query for type-count sidebar (category-scoped, no other filters)
  const { data: countPage } = useAssets({
    category: category !== "all" ? category : undefined,
    limit: 100,
  });
  const countItems = countPage?.items ?? [];

  const { data: topTagsData } = useTopTags();
  const topTags = topTagsData ?? [];

  const { data: authorsData } = useAuthors();
  const authorList = useMemo(
    () => (authorsData ?? []).slice().sort((a, b) => a.handle.localeCompare(b.handle)),
    [authorsData],
  );

  const filtered = resultsPage?.items ?? [];
  const totalCount = resultsPage?.total ?? 0;

  const typesByCat = useMemo<AssetType[]>(() => {
    const allTypes = Object.keys(TYPES) as AssetType[];
    if (category === "all") return allTypes;
    return allTypes.filter((t) => TYPES[t].cat === category);
  }, [category]);

  const typeCount = (t: AssetType): number =>
    countItems.filter((a) => a.type === t).length;

  const toggleType = (t: AssetType) =>
    setTypes((s) => {
      const n = new Set(s);
      if (n.has(t)) n.delete(t);
      else n.add(t);
      return n;
    });
  const toggleTag = (tg: string) =>
    setTags((s) => {
      const n = new Set(s);
      if (n.has(tg)) n.delete(tg);
      else n.add(tg);
      return n;
    });

  const reset = () => {
    setQ("");
    setRefine("");
    setCategory("all");
    setTypes(new Set<AssetType>());
    setTags(new Set<string>());
    setAuthor("");
    setSort("relevance");
    navigate("/catalog");
  };

  const displayTags = showAllTags ? topTags : topTags.slice(0, 16);

  const hasFilters = !!q || category !== "all" || types.size > 0 || tags.size > 0 || !!author;

  // Category counts from the count query (no other filters applied)
  const allCount = countPage?.total ?? 0;
  const catCount = (c: Category) => countItems.filter((a) => a.category === c).length;

  if (isError) {
    const msg = error instanceof Error ? error.message : "Unknown error";
    return <ErrorState message={msg} />;
  }

  return (
    <div className="container" style={{ marginTop: 36, marginBottom: 60 }}>
      <div style={{ marginBottom: 32 }}>
        <div className="eyebrow" style={{ marginBottom: 8 }}>
          Catalog
        </div>
        <h1 style={{ fontSize: 44, letterSpacing: "-0.015em", marginBottom: 8 }}>
          Browse the registry
        </h1>
        <p className="muted" style={{ fontSize: 15, maxWidth: "62ch" }}>
          Every asset shipped by CATO staff, filterable by category, type, tag, and author.
        </p>
      </div>

      <div className="catalog">
        {/* FILTERS */}
        <aside className="filter-side">
          <h3>Refine</h3>
          <input
            className="refine"
            placeholder="Refine within results…"
            value={refine}
            onChange={(e) => setRefine(e.target.value)}
          />
          {q && (
            <div style={{ marginTop: 6 }}>
              <span
                className="chip active"
                onClick={() => {
                  setQ("");
                  navigate("/catalog");
                }}
              >
                "{q}" <Icon name="x" size={10} />
              </span>
            </div>
          )}

          <h3>Category</h3>
          {(["all", "claude_code", "internal_tool"] as CategoryFilter[]).map((c) => (
            <label key={c} className="opt">
              <input
                type="radio"
                name="cat"
                checked={category === c}
                onChange={() => setCategory(c)}
              />
              {c === "all" ? "All" : CATEGORIES[c].label}
              <span className="count">
                {c === "all" ? allCount : catCount(c as Category)}
              </span>
            </label>
          ))}

          <h3>Type</h3>
          {typesByCat.map((t) => (
            <label key={t} className="opt">
              <input type="checkbox" checked={types.has(t)} onChange={() => toggleType(t)} />
              {TYPES[t].label}
              <span className="count">{typeCount(t)}</span>
            </label>
          ))}

          <h3>Tags</h3>
          <div className="tag-cloud">
            {displayTags.map(({ tag, count }) => (
              <button
                key={tag}
                className={`tag ${tags.has(tag) ? "active" : ""}`}
                onClick={() => toggleTag(tag)}
                style={tags.has(tag) ? { background: "var(--ink)", color: "var(--paper)" } : {}}
              >
                {tag}
                <span className="count">{count}</span>
              </button>
            ))}
          </div>
          {topTags.length > 16 && (
            <button
              onClick={() => setShowAllTags((v) => !v)}
              style={{
                background: "none",
                border: 0,
                color: "var(--ink-3)",
                fontSize: 11.5,
                marginTop: 8,
                cursor: "pointer",
                padding: 0,
                fontFamily: "var(--mono)",
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              {showAllTags ? "Show fewer" : `Show all ${topTags.length}`}
            </button>
          )}

          <h3>Author</h3>
          <select
            className="sel"
            value={author}
            onChange={(e) => setAuthor(e.target.value)}
          >
            <option value="">Anyone</option>
            {authorList.map((a) => (
              <option key={a.handle} value={a.handle}>
                {a.name} (@{a.handle})
              </option>
            ))}
          </select>

          <h3>Sort by</h3>
          <select
            className="sel"
            value={sort}
            onChange={(e) => setSort(e.target.value as SortKey)}
          >
            <option value="relevance">Relevance</option>
            <option value="newest">Newest</option>
            <option value="installs">Most installed</option>
            <option value="updated">Recently updated</option>
          </select>

          {hasFilters && (
            <button className="reset" onClick={reset}>
              Reset all filters
            </button>
          )}
        </aside>

        {/* RESULTS */}
        <div>
          <div className="catalog-head">
            <div className="count">
              <em>{isLoading ? "…" : totalCount}</em> result{totalCount === 1 ? "" : "s"}
            </div>
            <div className="view-toggle">
              <button className={view === "grid" ? "active" : ""} onClick={() => setView("grid")}>
                <Icon name="grid" size={11} /> Grid
              </button>
              <button className={view === "list" ? "active" : ""} onClick={() => setView("list")}>
                <Icon name="list" size={11} /> List
              </button>
            </div>
          </div>

          {hasFilters && (
            <div className="active-chips">
              {q && (
                <span className="chip active" onClick={() => setQ("")}>
                  Query: "{q}" <span className="x">×</span>
                </span>
              )}
              {category !== "all" && (
                <span className="chip active" onClick={() => setCategory("all")}>
                  {CATEGORIES[category].label} <span className="x">×</span>
                </span>
              )}
              {[...types].map((t) => (
                <span className="chip active" key={t} onClick={() => toggleType(t)}>
                  {TYPES[t].label} <span className="x">×</span>
                </span>
              ))}
              {[...tags].map((tg) => (
                <span className="chip active" key={tg} onClick={() => toggleTag(tg)}>
                  #{tg} <span className="x">×</span>
                </span>
              ))}
              {author && (
                <span className="chip active" onClick={() => setAuthor("")}>
                  by @{author} <span className="x">×</span>
                </span>
              )}
            </div>
          )}

          {isLoading ? (
            <LoadingState label="Fetching assets…" />
          ) : filtered.length === 0 ? (
            <div
              style={{
                padding: "80px 40px",
                textAlign: "center",
                border: "1px dashed var(--line)",
                borderRadius: 3,
              }}
            >
              <div className="eyebrow" style={{ marginBottom: 8 }}>
                No matches
              </div>
              <h3 style={{ fontSize: 22, marginBottom: 8 }}>No assets match those filters.</h3>
              <p className="muted" style={{ marginBottom: 20 }}>
                Try removing some, or publish one yourself.
              </p>
              <div style={{ display: "flex", gap: 8, justifyContent: "center" }}>
                <button className="btn btn-ghost" onClick={reset}>
                  Reset filters
                </button>
                <Link className="btn btn-primary" to="/publish">
                  Publish an asset
                </Link>
              </div>
            </div>
          ) : view === "grid" ? (
            <div className="grid-cards">
              {filtered.map((a) => (
                <AssetCard key={a.slug} asset={a} />
              ))}
            </div>
          ) : (
            <div className="list-rows">
              {filtered.map((a) => (
                <AssetRow key={a.slug} asset={a} />
              ))}
            </div>
          )}

          {!isLoading && filtered.length > 0 && filtered.length >= 12 && (
            <div style={{ textAlign: "center", marginTop: 32 }}>
              <button className="btn btn-ghost">Load more</button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
