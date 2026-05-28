import { useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useCurrentUser } from "../lib/auth";
import { useAssets } from "../lib/queries";

export function MyAssets() {
  const navigate = useNavigate();
  const { data: user, isLoading: authLoading } = useCurrentUser();

  useEffect(() => {
    if (!authLoading && user === null) {
      navigate("/login", { replace: true });
    }
  }, [authLoading, user, navigate]);

  const { data: page, isLoading: assetsLoading } = useAssets({
    author: user?.handle ?? "",
    limit: 100,
  });

  if (authLoading) {
    return (
      <div className="container" style={{ padding: "120px 0", textAlign: "center" }}>
        <p className="muted">Loading…</p>
      </div>
    );
  }

  // user is null — redirect handled by useEffect above; render nothing to avoid flash
  if (!user) return null;

  return (
    <div className="container" style={{ padding: "64px 0" }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>My assets</div>
      <h1 style={{ fontSize: 40, marginBottom: 32 }}>{user.name}</h1>

      {assetsLoading ? (
        <p className="muted">Loading your assets…</p>
      ) : !page || page.items.length === 0 ? (
        <div style={{ textAlign: "center", padding: "64px 0" }}>
          <p className="muted" style={{ marginBottom: 24 }}>
            You haven't published anything yet.
          </p>
          <Link className="btn btn-primary" to="/publish">
            Publish your first asset
          </Link>
        </div>
      ) : (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border, #e0e0e0)", textAlign: "left" }}>
              <th style={{ padding: "8px 12px 8px 0", fontWeight: 600 }}>Name</th>
              <th style={{ padding: "8px 12px", fontWeight: 600 }}>Title</th>
              <th style={{ padding: "8px 12px", fontWeight: 600 }}>Type</th>
              <th style={{ padding: "8px 12px", fontWeight: 600 }}>Version</th>
              <th style={{ padding: "8px 12px", fontWeight: 600 }}>Installs</th>
              <th style={{ padding: "8px 0 8px 12px", fontWeight: 600 }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {page.items.map((asset) => (
              <tr
                key={asset.slug}
                style={{ borderBottom: "1px solid var(--border-subtle, #f0f0f0)" }}
              >
                <td style={{ padding: "10px 12px 10px 0" }}>
                  <code style={{ fontSize: 12 }}>{asset.name}</code>
                </td>
                <td style={{ padding: "10px 12px" }}>{asset.title}</td>
                <td style={{ padding: "10px 12px", opacity: 0.6 }}>{asset.type}</td>
                <td style={{ padding: "10px 12px", opacity: 0.6 }}>{asset.version}</td>
                <td style={{ padding: "10px 12px", opacity: 0.6 }}>{asset.installs30}</td>
                <td style={{ padding: "10px 0 10px 12px" }}>
                  <Link
                    to={`/asset/${asset.slug}`}
                    className="btn btn-ghost btn-sm"
                    style={{ marginRight: 4 }}
                  >
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
