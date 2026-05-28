import { useNavigate } from "react-router-dom";
import { TYPES } from "../data/registry";
import type { Asset } from "../data/types";
import { TypeMono } from "./TypeMono";

export function AssetRow({ asset }: { asset: Asset }) {
  const navigate = useNavigate();
  return (
    <div className="asset-row" onClick={() => navigate(`/asset/${asset.slug}`)}>
      <TypeMono type={asset.type} />
      <div className="ar-name">
        <strong>{asset.title}</strong>
        <span className="sum">{asset.summary}</span>
      </div>
      <span className="ar-meta">{TYPES[asset.type].label}</span>
      <span className="ar-meta">{asset.installs30.toLocaleString()} installs</span>
      <span className="ar-meta">{asset.updated}</span>
    </div>
  );
}
