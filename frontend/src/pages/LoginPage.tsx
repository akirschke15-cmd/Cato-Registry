// SSO login page — no sidebar/header; used as the unauthenticated entry point.
// The "Sign in with SWA SSO" button will initiate the SAML redirect during
// auth integration (Task 007). For now it renders the shell.
function LoginPage() {
  function handleSsoSignIn() {
    // SAML redirect to SWA identity provider will be wired in Task 007
    window.location.href = "/auth/saml/login";
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4 relative overflow-hidden">
      {/* Animated background blobs — CSS only, no JS */}
      <div
        className="absolute top-1/4 left-1/4 w-72 h-72 rounded-full opacity-[0.07] pointer-events-none"
        style={{
          background: "radial-gradient(circle, #304CB2 0%, transparent 70%)",
          animation: "blob-drift 10s ease-in-out infinite",
        }}
        aria-hidden="true"
      />
      <div
        className="absolute bottom-1/4 right-1/3 w-96 h-96 rounded-full opacity-[0.05] pointer-events-none"
        style={{
          background: "radial-gradient(circle, #4A6BD6 0%, transparent 70%)",
          animation: "blob-drift 14s ease-in-out infinite reverse",
          animationDelay: "-4s",
        }}
        aria-hidden="true"
      />
      <div
        className="absolute top-1/2 right-1/4 w-64 h-64 rounded-full opacity-[0.04] pointer-events-none"
        style={{
          background: "radial-gradient(circle, #FFBF00 0%, transparent 70%)",
          animation: "blob-drift 12s ease-in-out infinite",
          animationDelay: "-7s",
        }}
        aria-hidden="true"
      />

      {/* Login card — glassmorphism */}
      <div className="relative w-full max-w-sm bg-slate-900/60 backdrop-blur-2xl border border-white/[0.08] rounded-2xl shadow-[0_24px_64px_rgba(0,0,0,0.6)] p-8 flex flex-col items-center gap-7 animate-fade-in">
        {/* Inner highlight edge */}
        <div
          className="absolute inset-0 rounded-2xl pointer-events-none"
          style={{
            background: "linear-gradient(135deg, rgba(255,255,255,0.04) 0%, transparent 50%)",
          }}
          aria-hidden="true"
        />

        {/* Logo mark */}
        <div className="relative">
          {/* Glow halo */}
          <div
            className="absolute inset-0 rounded-xl bg-swa-blue/40 blur-lg scale-150"
            aria-hidden="true"
          />
          <span className="relative flex w-14 h-14 rounded-xl bg-gradient-to-br from-swa-blue to-swa-blue-light items-center justify-center shadow-glow-md">
            <svg
              className="w-8 h-8 text-white"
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
        </div>

        {/* Heading */}
        <div className="text-center">
          <h1 className="text-2xl font-semibold text-slate-100 tracking-[0.2em]">
            WAYPOINT
          </h1>
          <p className="mt-1.5 text-sm text-slate-600">
            Visibility Dashboard
          </p>
        </div>

        {/* Sign-in button — gradient */}
        <button
          onClick={handleSsoSignIn}
          className={[
            "w-full flex items-center justify-center gap-2.5 px-4 py-3 rounded-xl",
            "bg-gradient-to-r from-swa-blue to-swa-blue-light",
            "hover:from-swa-blue-light hover:to-swa-blue",
            "text-white font-medium text-sm",
            "shadow-glow-sm hover:shadow-glow-md",
            "transition-all duration-200",
            "focus:outline-none focus:ring-2 focus:ring-swa-blue/50 focus:ring-offset-2 focus:ring-offset-transparent",
          ].join(" ")}
          aria-label="Sign in with SWA SSO"
        >
          {/* SSO key icon */}
          <svg
            className="w-4 h-4 opacity-80"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z"
            />
          </svg>
          Sign in with SWA SSO
        </button>

        <p className="text-[11px] text-slate-700 text-center leading-relaxed">
          Authorized Southwest Airlines personnel only
        </p>
      </div>
    </div>
  );
}

export default LoginPage;
