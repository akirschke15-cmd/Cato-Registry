import { Link } from "react-router-dom";
import { TYPES } from "../data/registry";
import type { Asset } from "../data/types";
import { TypeMono } from "./TypeMono";

export function AssetCard({ asset }: { asset: Asset }) {
  const t = TYPES[asset.type];
  const cardStyle = { ["--accent" as string]: t.accent } as React.CSSProperties;
  return (
    <Link to={`/asset/${asset.slug}`} className="asset-card" style={cardStyle}>
      <div className="ac-top">
        <div className="ac-type-row">
          <TypeMono type={asset.type} size="sm" />
          <span className="chip">{t.label}</span>
        </div>
        <span
          className="muted-2"
          style={{
            fontFamily: "var(--mono)",
            fontSize: 10,
            color: "rgba(250,250,247,0.4)",
            letterSpacing: "0.04em",
          }}
        >
          v{asset.version}
        </span>
      </div>
      <div>
        <h3 className="ac-title">{asset.title}</h3>
        <p className="ac-summary">{asset.summary}</p>
      </div>
      <div className="ac-tags">
        {asset.tags.slice(0, 3).map((tg) => (
          <span className="ac-tag" key={tg}>
            #{tg}
          </span>
        ))}
        {asset.tags.length > 3 && <span className="ac-tag">+{asset.tags.length - 3}</span>}
      </div>
      <div className="ac-foot">
        <span className="author">
          <span className="av" style={{ background: t.accent, color: "var(--paper)" }}>
            {asset.author.av}
          </span>
          {asset.author.handle}
        </span>
        <span className="installs">
          {asset.installs30.toLocaleString()} installs · {asset.updated}
        </span>
      </div>
    </Link>
  );
}
