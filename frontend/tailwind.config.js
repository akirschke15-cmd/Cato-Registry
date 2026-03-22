/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: "#060918",
          mid: "#0C1222",
          light: "#0F172A",
          lighter: "#1E293B",
        },
        swa: {
          blue: "#304CB2",
          "blue-light": "#4A6BD6",
          red: "#C8102E",
          gold: "#FFBF00",
        },
        success: "#22C55E",
        warning: "#FFBF00",
        error: "#C8102E",
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      fontWeight: {
        light: "300",
      },
      letterSpacing: {
        tighter: "-0.025em",
        tight: "-0.015em",
      },
      lineHeight: {
        relaxed: "1.7",
      },
      backdropBlur: {
        xs: "4px",
        sm: "8px",
        DEFAULT: "12px",
        md: "16px",
        lg: "20px",
        xl: "24px",
        "2xl": "32px",
        "3xl": "48px",
      },
      boxShadow: {
        "glow-sm": "0 0 12px rgba(48, 76, 178, 0.25)",
        "glow-md": "0 0 24px rgba(48, 76, 178, 0.3)",
        "glow-lg": "0 0 40px rgba(48, 76, 178, 0.35)",
        "glow-success": "0 0 12px rgba(34, 197, 94, 0.3)",
        "glow-warning": "0 0 12px rgba(255, 191, 0, 0.3)",
        "glow-error": "0 0 12px rgba(200, 16, 46, 0.3)",
        "card": "0 4px 24px rgba(0, 0, 0, 0.4)",
        "card-hover": "0 8px 40px rgba(0, 0, 0, 0.5)",
        "glass": "0 4px 24px rgba(0, 0, 0, 0.3), inset 0 1px 0 rgba(255,255,255,0.04)",
      },
      animation: {
        "fade-in": "fadeIn 0.4s ease-out both",
        "slide-in": "slideIn 0.3s ease-out both",
        "shimmer": "shimmer 2s infinite linear",
        "glow-pulse": "glow-pulse 2.5s ease-in-out infinite",
        "health-pulse": "health-pulse 2s ease-in-out infinite",
        "gradient-rotate": "gradient-rotate 6s ease infinite",
        "blob-drift": "blob-drift 8s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        slideIn: {
          "0%": { opacity: "0", transform: "translateX(-12px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-400px 0" },
          "100%": { backgroundPosition: "400px 0" },
        },
        "glow-pulse": {
          "0%, 100%": { boxShadow: "0 0 8px rgba(48,76,178,0.2)" },
          "50%": { boxShadow: "0 0 20px rgba(48,76,178,0.45)" },
        },
        "health-pulse": {
          "0%, 100%": { opacity: "1", transform: "scale(1)" },
          "50%": { opacity: "0.6", transform: "scale(1.35)" },
        },
        "gradient-rotate": {
          "0%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
          "100%": { backgroundPosition: "0% 50%" },
        },
        "blob-drift": {
          "0%, 100%": { transform: "translate(0, 0) scale(1)" },
          "33%": { transform: "translate(30px, -20px) scale(1.05)" },
          "66%": { transform: "translate(-20px, 15px) scale(0.97)" },
        },
      },
    },
  },
  plugins: [],
};
