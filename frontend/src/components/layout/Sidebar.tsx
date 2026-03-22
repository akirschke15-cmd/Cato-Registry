import { NavLink } from "react-router-dom";
import UserMenu from "./UserMenu";

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

interface NavItem {
  label: string;
  href: string;
  icon: React.ReactNode;
}

const NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    href: "/dashboard",
    icon: (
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
          d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"
        />
      </svg>
    ),
  },
  {
    label: "Workstreams",
    href: "/workstreams",
    icon: (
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
          d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2"
        />
      </svg>
    ),
  },
  {
    label: "Settings",
    href: "/settings",
    icon: (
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
          d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
        />
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
        />
      </svg>
    ),
  },
];

function Sidebar({ isOpen, onClose }: SidebarProps) {
  // On tablet (640–1023px): icon-only (64px wide). On desktop (1024px+): full (256px).
  // On mobile (<640px): off-canvas drawer controlled by isOpen.
  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-20 lg:hidden"
          aria-hidden="true"
          onClick={onClose}
        />
      )}

      <aside
        role="navigation"
        aria-label="Main navigation"
        className={[
          // Base layout
          "fixed top-0 left-0 h-full z-30 flex flex-col",
          // Glassmorphism surface
          "bg-slate-900/40 backdrop-blur-2xl border-r border-white/[0.04]",
          // Smooth width transition
          "transition-all duration-300 ease-in-out",
          // Mobile: drawer — slides in/out
          "w-64",
          isOpen ? "translate-x-0" : "-translate-x-full",
          // Tablet: always visible, icon-only (64px)
          "sm:translate-x-0 sm:w-16",
          // Desktop: always visible, full width (256px)
          "lg:w-64",
        ].join(" ")}
      >
        {/* Logo */}
        <div className="flex items-center h-16 px-4 border-b border-white/[0.04] flex-shrink-0">
          <span className="flex items-center gap-3">
            {/* Icon mark — with subtle glow halo */}
            <span className="relative flex-shrink-0">
              {/* Glow halo behind the icon */}
              <span
                className="absolute inset-0 rounded-lg bg-swa-blue/30 blur-md scale-125"
                aria-hidden="true"
              />
              <span className="relative flex w-8 h-8 rounded-lg bg-gradient-to-br from-swa-blue to-swa-blue-light items-center justify-center shadow-glow-sm">
                <svg
                  className="w-5 h-5 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M13 10V3L4 14h7v7l9-11h-7z"
                  />
                </svg>
              </span>
            </span>
            {/* Wordmark — hidden on tablet, visible on mobile drawer + desktop */}
            <span className="font-semibold text-sm tracking-[0.18em] text-slate-100 sm:hidden lg:inline-block">
              WAYPOINT
            </span>
          </span>

          {/* Close button — mobile only */}
          <button
            onClick={onClose}
            aria-label="Close navigation"
            className="ml-auto text-slate-500 hover:text-slate-200 transition-colors duration-200 lg:hidden"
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
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto py-4 px-2" aria-label="Sidebar">
          <ul role="list" className="flex flex-col gap-0.5">
            {NAV_ITEMS.map((item) => (
              <li key={item.href}>
                <NavLink
                  to={item.href}
                  onClick={onClose}
                  aria-label={item.label}
                  className={({ isActive }) =>
                    [
                      "relative flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium",
                      "transition-all duration-200",
                      "focus:outline-none focus:ring-2 focus:ring-swa-blue/50",
                      isActive
                        ? [
                            "bg-swa-blue/15 text-slate-100",
                            "shadow-[inset_2px_0_0_0_#304CB2]",
                            "shadow-glow-sm",
                          ].join(" ")
                        : "text-slate-500 hover:bg-white/[0.04] hover:text-slate-200",
                    ].join(" ")
                  }
                >
                  {/* Icon always visible */}
                  <span className="flex-shrink-0">{item.icon}</span>
                  {/* Label: hidden on tablet, shown on mobile drawer + desktop */}
                  <span className="sm:hidden lg:inline-block">{item.label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        {/* User menu at bottom */}
        <div className="flex-shrink-0 px-2 py-4 border-t border-white/[0.04]">
          {/* On tablet (sm–lg), pass collapsed=true to show avatar only */}
          <div className="sm:hidden lg:block">
            <UserMenu collapsed={false} />
          </div>
          <div className="hidden sm:block lg:hidden">
            <UserMenu collapsed={true} />
          </div>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;
