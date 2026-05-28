import { useQuery } from "@tanstack/react-query";
import type {
  BackendAsset,
  BackendAssetSummary,
  BackendAuthor,
  CategoryDef,
  Page,
  TagCount,
  TypeDef,
} from "../data/types";
import { api } from "./api";

// ---------------------------------------------------------------------------
// Meta
// ---------------------------------------------------------------------------

export function useTypes() {
  return useQuery({
    queryKey: ["meta", "types"],
    queryFn: async () =>
      (await api.get<({ key: string } & TypeDef)[]>("/meta/types")).data,
    staleTime: 60 * 60 * 1000,
  });
}

export function useCategories() {
  return useQuery({
    queryKey: ["meta", "categories"],
    queryFn: async () =>
      (await api.get<({ key: string } & CategoryDef)[]>("/meta/categories")).data,
    staleTime: 60 * 60 * 1000,
  });
}

// ---------------------------------------------------------------------------
// Tags
// ---------------------------------------------------------------------------

export function useTopTags() {
  return useQuery({
    queryKey: ["tags"],
    queryFn: async () => (await api.get<TagCount[]>("/tags")).data,
    staleTime: 60 * 1000,
  });
}

// ---------------------------------------------------------------------------
// Assets
// ---------------------------------------------------------------------------

export interface AssetListFilters {
  q?: string;
  type?: string[];
  tag?: string[];
  category?: string;
  author?: string;
  sort?: string;
  limit?: number;
  offset?: number;
}

export function useAssets(filters: AssetListFilters) {
  return useQuery({
    queryKey: ["assets", "list", filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters.q) params.set("q", filters.q);
      if (filters.category) params.set("category", filters.category);
      if (filters.author) params.set("author", filters.author);
      if (filters.sort) params.set("sort", filters.sort);
      if (filters.limit != null) params.set("limit", String(filters.limit));
      if (filters.offset != null) params.set("offset", String(filters.offset));
      for (const t of filters.type ?? []) params.append("type", t);
      for (const t of filters.tag ?? []) params.append("tag", t);
      return (await api.get<Page<BackendAssetSummary>>("/assets", { params })).data;
    },
  });
}

export function useAsset(slug: string) {
  return useQuery({
    queryKey: ["assets", "detail", slug],
    queryFn: async () => (await api.get<BackendAsset>(`/assets/${slug}`)).data,
    enabled: !!slug,
  });
}

// ---------------------------------------------------------------------------
// Authors
// ---------------------------------------------------------------------------

export function useAuthors() {
  return useQuery({
    queryKey: ["authors"],
    queryFn: async () => (await api.get<BackendAuthor[]>("/authors")).data,
    staleTime: 5 * 60 * 1000,
  });
}

// ---------------------------------------------------------------------------
// Home stats
// ---------------------------------------------------------------------------

interface ContribOut {
  author: BackendAuthor;
  asset_count: number;
  installs_all: number;
}

export interface HomeStatsOut {
  totals: {
    assets: number;
    publishers: number;
    /** installs_30d aliased to "installs30" by Pydantic */
    installs30: number;
    tag_count: number;
  };
  featured: BackendAssetSummary[];
  recent: BackendAssetSummary[];
  top_contributors: ContribOut[];
}

export function useHomeStats() {
  return useQuery({
    queryKey: ["stats", "home"],
    queryFn: async () => (await api.get<HomeStatsOut>("/stats/home")).data,
    staleTime: 30 * 1000,
  });
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

export interface DashboardMetric {
  key: string;
  label: string;
  value: number;
  delta_pct: number | null;
}

export interface DashboardActor {
  handle: string;
  name: string;
  role: string;
  av: string;
  color: string;
}

export interface DashboardActivityItem {
  type: "publish" | "update";
  actor: DashboardActor;
  target_slug: string;
  target_title: string;
  occurred_at: string;
}

export interface DashboardVelocityBucket {
  week_start: string;
  publishes: number;
  updates: number;
}

export interface DashboardContributor {
  author: DashboardActor;
  asset_count: number;
  installs_all: number;
}

export interface DashboardTopAsset {
  slug: string;
  title: string;
  type: string;
  installs_30d: number;
}

export interface DashboardOut {
  top_metrics: DashboardMetric[];
  activity: DashboardActivityItem[];
  velocity: DashboardVelocityBucket[];
  contributors: DashboardContributor[];
  top_assets: DashboardTopAsset[];
}

export function useDashboard() {
  return useQuery({
    queryKey: ["stats", "dashboard"],
    queryFn: async () => (await api.get<DashboardOut>("/stats/dashboard")).data,
    staleTime: 30 * 1000,
  });
}

// ---------------------------------------------------------------------------
// Installs
// ---------------------------------------------------------------------------

export async function recordInstall(slug: string, method: string): Promise<void> {
  await api.post(`/installs/${slug}`, { method });
}
