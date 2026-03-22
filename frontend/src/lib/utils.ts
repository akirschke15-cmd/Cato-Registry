import { clsx, type ClassValue } from "clsx";

export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}

export const GLASS_CARD = "bg-slate-800/30 backdrop-blur-xl border border-white/[0.06] rounded-xl";

export function formatDate(dateStr: string | null, format: "short" | "long" = "short"): string {
  if (!dateStr) return "—";
  const options: Intl.DateTimeFormatOptions = format === "long"
    ? { month: "long", day: "numeric", year: "numeric" }
    : { month: "short", day: "numeric", year: "numeric" };
  return new Date(dateStr).toLocaleDateString("en-US", options);
}
