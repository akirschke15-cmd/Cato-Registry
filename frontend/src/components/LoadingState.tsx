export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>One moment</div>
      <p className="muted">{label}</p>
    </div>
  );
}
