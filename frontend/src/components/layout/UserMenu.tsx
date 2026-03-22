import { useState, useRef, useEffect } from "react";

interface UserMenuProps {
  collapsed?: boolean;
}

// Placeholder user data until auth integration is complete
const PLACEHOLDER_USER = {
  name: "Alex Carter",
  role: "Admin",
  initials: "AC",
} as const;

function UserMenu({ collapsed = false }: UserMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div ref={menuRef} className="relative">
      <button
        onClick={() => setIsOpen((prev) => !prev)}
        aria-haspopup="true"
        aria-expanded={isOpen}
        aria-label={`User menu for ${PLACEHOLDER_USER.name}`}
        className="flex items-center gap-3 w-full px-2 py-2 rounded-lg hover:bg-white/[0.04] transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-swa-blue/50"
      >
        {/* Avatar with gradient ring border */}
        <span
          className="flex-shrink-0 relative"
          aria-hidden="true"
        >
          {/* Gradient ring */}
          <span className="absolute inset-0 rounded-full bg-gradient-to-br from-swa-blue via-swa-blue-light to-swa-gold/50 p-px blur-[1px]" />
          <span className="relative flex w-8 h-8 rounded-full bg-gradient-to-br from-swa-blue to-swa-blue-light items-center justify-center text-white text-xs font-semibold ring-2 ring-white/10">
            {PLACEHOLDER_USER.initials}
          </span>
        </span>

        {/* Name + role — hidden when sidebar is icon-only */}
        {!collapsed && (
          <span className="flex flex-col items-start min-w-0">
            <span className="text-sm font-medium text-slate-300 truncate leading-tight">
              {PLACEHOLDER_USER.name}
            </span>
            <span className="text-[11px] text-slate-600 leading-tight">
              {PLACEHOLDER_USER.role}
            </span>
          </span>
        )}
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div
          role="menu"
          className="absolute bottom-full left-0 mb-2 w-56 rounded-xl bg-slate-900/80 backdrop-blur-xl border border-white/[0.08] shadow-[0_8px_32px_rgba(0,0,0,0.5)] py-1 z-[100] animate-fade-in"
        >
          {/* Profile info header */}
          <div className="px-4 py-3 border-b border-white/[0.06]">
            <p className="text-sm font-medium text-slate-200">
              {PLACEHOLDER_USER.name}
            </p>
            <span className="inline-block mt-1.5 px-2 py-0.5 rounded-full bg-swa-blue/20 text-swa-blue-light text-[11px] font-medium tracking-wide">
              {PLACEHOLDER_USER.role}
            </span>
          </div>

          {/* Menu items */}
          <button
            role="menuitem"
            className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-slate-400 hover:bg-white/[0.04] hover:text-slate-200 transition-all duration-150 focus:outline-none focus:bg-white/[0.04]"
            onClick={() => setIsOpen(false)}
          >
            Profile
          </button>

          <div className="border-t border-white/[0.06] mt-1 pt-1">
            <button
              role="menuitem"
              className="flex items-center gap-2 w-full px-4 py-2.5 text-sm text-error/80 hover:bg-error/[0.06] hover:text-error transition-all duration-150 focus:outline-none focus:bg-error/[0.06]"
              onClick={() => {
                setIsOpen(false);
                // Auth logout will be wired in during SSO integration
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default UserMenu;
