import { TYPES } from "../data/registry";
import type { AssetType } from "../data/types";

interface TypeMonoProps {
  type: AssetType;
  size?: "sm" | "md" | "lg";
}

export function TypeMono({ type, size = "md" }: TypeMonoProps) {
  const t = TYPES[type];
  if (!t) return null;
  const cls = size === "sm" ? "type-mono sm" : size === "lg" ? "type-mono lg" : "type-mono";
  const style = { ["--accent" as string]: t.accent, background: "var(--ink-2)" } as React.CSSProperties;
  return (
    <span className={cls} style={style}>
      {t.mono}
    </span>
  );
}
