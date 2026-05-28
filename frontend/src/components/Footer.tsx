import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="row">
          <div>
            <p className="tag-line">An internal record of everything the institute is building.</p>
            <p className="muted" style={{ maxWidth: "42ch" }}>
              Browse skills, agents, MCP servers, scripts, libraries, and prompts shipped by CATO
              staff — and the install command for each.
            </p>
          </div>
          <div>
            <h5>The registry</h5>
            <Link to="/">About</Link>
            <Link to="/publish">How to publish</Link>
            <Link to="/style-guide">Style guide</Link>
            <Link to="/">Report an issue</Link>
          </div>
          <div>
            <h5>For leadership</h5>
            <Link to="/dashboard">Dashboard</Link>
            <Link to="/admin">Admin</Link>
            <Link to="/">Coverage gaps</Link>
          </div>
          <div>
            <h5>Get involved</h5>
            <Link to="/publish">Publish an asset</Link>
            <Link to="/">Suggest a tag</Link>
            <Link to="/">Office hours</Link>
          </div>
        </div>
        <div className="meta">
          <span>CATO Asset Registry · build v0.7.3 · deployed 2026-05-26 14:22 UTC</span>
          <span>Internal use only · ✦ AI summaries reviewed quarterly</span>
        </div>
      </div>
    </footer>
  );
}
