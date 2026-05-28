import { useRef, type FormEvent } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useCurrentUser, useLogout } from "../lib/auth";
import { Icon } from "./Icon";

export function Header() {
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const currentQ = searchParams.get("q") || "";
  const { data: user } = useCurrentUser();
  const logout = useLogout();

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    const q = (inputRef.current?.value || "").trim();
    navigate("/catalog" + (q ? `?q=${encodeURIComponent(q)}` : ""));
  };

  const isActive = (path: string): boolean => {
    if (path === "/catalog") return location.pathname.startsWith("/catalog");
    return location.pathname === path;
  };

  return (
    <header className="site-header">
      <div className="container row">
        <Link to="/" className="wordmark" aria-label="CATO Registry">
          <span className="mark">C</span>
          <span className="name">Registry</span>
          <span className="sub">CATO · INTERNAL</span>
        </Link>
        <div className="header-mid" style={{ display: "flex", alignItems: "center", gap: 24 }}>
          <nav className="nav-links">
            <Link to="/catalog" className={isActive("/catalog") ? "active" : ""}>
              Browse
            </Link>
            <Link to="/publish" className={isActive("/publish") ? "active" : ""}>
              Publish
            </Link>
            <Link to="/dashboard" className={isActive("/dashboard") ? "active" : ""}>
              Dashboard
            </Link>
          </nav>
          <form className="header-search" onSubmit={onSubmit}>
            <span className="mag">
              <Icon name="search" size={14} />
            </span>
            <input ref={inputRef} placeholder="Search the registry…" defaultValue={currentQ} />
            <span className="spark" title="Semantic search — Phase 2">
              <Icon name="sparkle" size={12} />
            </span>
          </form>
        </div>
        <div className="header-right">
          {user ? (
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Link to="/publish" className="btn btn-ghost btn-sm">Publish</Link>
              <Link to="/my-assets" className="btn btn-ghost btn-sm">My assets</Link>
              <button className="btn btn-ghost btn-sm" onClick={logout}>Sign out</button>
            </div>
          ) : (
            <Link to="/login" className="signin-btn">Sign in</Link>
          )}
        </div>
      </div>
    </header>
  );
}
