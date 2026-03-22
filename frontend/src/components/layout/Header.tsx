import { Link } from "react-router-dom";

export interface Breadcrumb {
  label: string;
  href?: string;
}

interface HeaderProps {
  title: string;
  breadcrumbs?: Breadcrumb[];
  onRefresh?: () => void;
  isRefreshing?: boolean;
  /** Opens the mobile sidebar drawer */
  onMenuOpen: () => void;
}

function Header({
  title,
  breadcrumbs = [],
  onRefresh,
  isRefreshing = false,
  onMenuOpen,
}: HeaderProps) {
  return (
    <header
      // Transparent header — depth from the bottom border only
      className="sticky top-0 z-20 flex items-center h-16 px-4 sm:px-6 bg-transparent border-b border-white/[0.06] gap-4 backdrop-blur-md"
      aria-label="Page header"
    >
      {/* Hamburger — mobile only */}
      <button
        onClick={onMenuOpen}
        aria-label="Open navigation menu"
        className="flex-shrink-0 text-slate-500 hover:text-slate-200 transition-colors duration-200 lg:hidden focus:outline-none focus:ring-2 focus:ring-swa-blue/50 rounded-lg p-1"
      >
        <svg
          className="w-5 h-5"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M4 6h16M4 12h16M4 18h16"
          />
        </svg>
      </button>

      {/* Title + breadcrumbs */}
      <div className="flex-1 min-w-0">
        {breadcrumbs.length > 0 && (
          <nav aria-label="Breadcrumb" className="mb-0.5">
            <ol className="flex items-center gap-1.5 text-[11px] text-slate-600">
              {breadcrumbs.map((crumb, index) => (
                <li key={index} className="flex items-center gap-1.5">
                  {index > 0 && (
                    <span aria-hidden="true" className="select-none text-slate-700">
                      /
                    </span>
                  )}
                  {crumb.href ? (
                    <Link
                      to={crumb.href}
                      className="hover:text-slate-400 transition-colors duration-150 focus:outline-none focus:underline"
                    >
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className="text-slate-500">{crumb.label}</span>
                  )}
                </li>
              ))}
            </ol>
          </nav>
        )}

        <h1 className="text-base font-semibold text-slate-100 truncate leading-tight tracking-tight">
          {title}
        </h1>
      </div>

      {/* Actions — right side */}
      {onRefresh && (
        <button
          onClick={onRefresh}
          disabled={isRefreshing}
          aria-label={isRefreshing ? "Refreshing data…" : "Refresh data"}
          className={[
            "flex-shrink-0 flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm",
            "border border-white/[0.08] text-slate-500",
            "hover:bg-white/[0.04] hover:text-slate-200 hover:border-white/[0.14]",
            "transition-all duration-200",
            "focus:outline-none focus:ring-2 focus:ring-swa-blue/50",
            "disabled:opacity-40 disabled:cursor-not-allowed",
          ].join(" ")}
        >
          <svg
            className={["w-3.5 h-3.5", isRefreshing ? "animate-spin" : ""].join(
              " "
            )}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          <span className="hidden sm:inline text-xs">Refresh</span>
        </button>
      )}
    </header>
  );
}

export default Header;
