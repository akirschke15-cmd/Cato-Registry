import { formatDistanceToNow, parseISO } from "date-fns";
import { useNavigate } from "react-router-dom";
import { TYPES } from "../data/lookups";
import type { BackendAssetSummary } from "../data/types";
import { TypeMono } from "./TypeMono";

export function AssetRow({ asset }: { asset: BackendAssetSummary }) {
  const navigate = useNavigate();
  const updatedLabel = formatDistanceToNow(parseISO(asset.updated_at), { addSuffix: true });
  return (
    <div className="asset-row" onClick={() => navigate(`/asset/${asset.slug}`)}>
      <TypeMono type={asset.type} />
      <div className="ar-name">
        <strong>{asset.title}</strong>
        <span className="sum">{asset.summary}</span>
      </div>
      <span className="ar-meta">{TYPES[asset.type].label}</span>
      <span className="ar-meta">{asset.installs30.toLocaleString()} installs</span>
      <span className="ar-meta">{updatedLabel}</span>
    </div>
  );
}
