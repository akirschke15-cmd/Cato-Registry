export function ErrorState({ message }: { message: string }) {
  return (
    <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
      <div className="eyebrow" style={{ marginBottom: 8, color: "var(--crimson)" }}>
        Something went wrong
      </div>
      <h1 style={{ fontSize: 36, marginBottom: 12 }}>We couldn't load this page</h1>
      <p className="muted">{message}</p>
    </div>
  );
}
