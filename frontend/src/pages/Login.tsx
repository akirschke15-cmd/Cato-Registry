export function Login() {
  return (
    <div className="container" style={{ padding: "120px 0", maxWidth: 480 }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>Sign in</div>
      <h1 style={{ fontSize: 44, marginBottom: 12 }}>Welcome back</h1>
      <p className="muted" style={{ marginBottom: 24 }}>
        Browse the registry without an account. Sign in to publish.
      </p>
      <a
        className="btn btn-primary btn-lg"
        href="/api/auth/github/start"
        style={{ width: "100%", justifyContent: "center", display: "flex" }}
      >
        Sign in with GitHub
      </a>
    </div>
  );
}
