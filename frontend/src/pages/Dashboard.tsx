import { formatDistanceToNow } from "date-fns";
import { Navigate } from "react-router-dom";
import { ErrorState } from "../components/ErrorState";
import { LoadingState } from "../components/LoadingState";
import { useCurrentUser } from "../lib/auth";
import { useDashboard } from "../lib/queries";

export function Dashboard() {
  const { data: user, isLoading: authLoading } = useCurrentUser();
  const { data, isLoading: dashLoading, isError, error } = useDashboard();

  if (authLoading) return <LoadingState label="Checking credentials…" />;
  if (user === null) return <Navigate to="/login" replace />;
  if (dashLoading) return <LoadingState label="Loading dashboard…" />;
  if (isError) {
    const msg = error instanceof Error ? error.message : "Unknown error";
    return <ErrorState message={msg} />;
  }
  if (!data) return null;

  return (
    <div className="container" style={{ padding: "48px 0 80px" }}>
      <div className="eyebrow" style={{ marginBottom: 8 }}>Leadership view</div>
      <h1 style={{ fontSize: 40, marginBottom: 32 }}>Registry Dashboard</h1>

      {/* Top metrics strip */}
      <div className="stat-strip" style={{ marginBottom: 48 }}>
        {data.top_metrics.map((m) => (
          <div key={m.key} className="stat">
            <div className="stat-value">{m.value.toLocaleString()}</div>
            <div className="stat-label muted">{m.label}</div>
          </div>
        ))}
      </div>

      {/* Velocity — 12 weekly buckets */}
      <section style={{ marginBottom: 48 }}>
        <div className="section-head">Publish velocity · last 12 weeks</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border, #e0e0e0)", textAlign: "left" }}>
              <th style={{ padding: "6px 12px 6px 0", fontWeight: 600 }}>Week of</th>
              <th style={{ padding: "6px 12px", fontWeight: 600 }}>Publishes</th>
              <th style={{ padding: "6px 0 6px 12px", fontWeight: 600 }}>Updates</th>
            </tr>
          </thead>
          <tbody>
            {data.velocity.map((b) => (
              <tr
                key={b.week_start}
                style={{ borderBottom: "1px solid var(--border-subtle, #f0f0f0)" }}
              >
                <td style={{ padding: "7px 12px 7px 0" }}>{b.week_start}</td>
                <td style={{ padding: "7px 12px" }}>{b.publishes}</td>
                <td style={{ padding: "7px 0 7px 12px" }}>{b.updates}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* Activity feed — last 25 events */}
      <section style={{ marginBottom: 48 }}>
        <div className="section-head">Recent activity</div>
        <ol style={{ margin: 0, padding: "0 0 0 20px", fontSize: 14, lineHeight: 1.7 }}>
          {data.activity.map((item, i) => (
            <li key={`${item.target_slug}-${i}`} style={{ marginBottom: 6 }}>
              <strong>{item.actor.name}</strong>{" "}
              {item.type === "publish" ? "published" : "updated"}{" "}
              <em>{item.target_title}</em>{" "}
              <span className="muted" style={{ fontSize: 12 }}>
                {formatDistanceToNow(new Date(item.occurred_at), { addSuffix: true })}
              </span>
            </li>
          ))}
        </ol>
      </section>

      {/* Top contributors */}
      <section style={{ marginBottom: 48 }}>
        <div className="section-head">Top contributors</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border, #e0e0e0)", textAlign: "left" }}>
              <th style={{ padding: "6px 12px 6px 0", fontWeight: 600 }}>Name</th>
              <th style={{ padding: "6px 12px", fontWeight: 600 }}>Assets</th>
              <th style={{ padding: "6px 0 6px 12px", fontWeight: 600 }}>Installs (all)</th>
            </tr>
          </thead>
          <tbody>
            {data.contributors.map((c) => (
              <tr
                key={c.author.handle}
                style={{ borderBottom: "1px solid var(--border-subtle, #f0f0f0)" }}
              >
                <td style={{ padding: "7px 12px 7px 0" }}>
                  <span
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      justifyContent: "center",
                      width: 28,
                      height: 28,
                      borderRadius: "50%",
                      background: c.author.color,
                      color: "#fff",
                      fontSize: 11,
                      fontWeight: 700,
                      marginRight: 8,
                    }}
                  >
                    {c.author.av}
                  </span>
                  {c.author.name}
                </td>
                <td style={{ padding: "7px 12px" }}>{c.asset_count}</td>
                <td style={{ padding: "7px 0 7px 12px" }}>{c.installs_all}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* Top assets */}
      <section>
        <div className="section-head">Top assets by recent activity</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border, #e0e0e0)", textAlign: "left" }}>
              <th style={{ padding: "6px 12px 6px 0", fontWeight: 600 }}>Title</th>
              <th style={{ padding: "6px 12px", fontWeight: 600 }}>Type</th>
              <th style={{ padding: "6px 0 6px 12px", fontWeight: 600 }}>Installs (30d)</th>
            </tr>
          </thead>
          <tbody>
            {data.top_assets.map((a) => (
              <tr
                key={a.slug}
                style={{ borderBottom: "1px solid var(--border-subtle, #f0f0f0)" }}
              >
                <td style={{ padding: "7px 12px 7px 0" }}>{a.title}</td>
                <td style={{ padding: "7px 12px" }}>
                  <code style={{ fontSize: 12 }}>{a.type}</code>
                </td>
                <td style={{ padding: "7px 0 7px 12px" }}>{a.installs_30d}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
