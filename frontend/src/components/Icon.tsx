interface IconProps {
  name:
    | "search"
    | "sparkle"
    | "arrow"
    | "github"
    | "copy"
    | "check"
    | "close"
    | "share"
    | "down"
    | "grid"
    | "list"
    | "trend"
    | "x";
  size?: number;
}

export function Icon({ name, size = 14 }: IconProps) {
  const props = {
    width: size,
    height: size,
    viewBox: "0 0 16 16",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.5,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };
  switch (name) {
    case "search":
      return (
        <svg {...props}>
          <circle cx="7" cy="7" r="4.5" />
          <path d="m10.5 10.5 3 3" />
        </svg>
      );
    case "sparkle":
      return (
        <svg {...props}>
          <path d="M8 2v3M8 11v3M2 8h3M11 8h3M4.5 4.5l2 2M9.5 9.5l2 2M11.5 4.5l-2 2M6.5 9.5l-2 2" />
        </svg>
      );
    case "arrow":
      return (
        <svg {...props}>
          <path d="M3 8h10M9 4l4 4-4 4" />
        </svg>
      );
    case "github":
      return (
        <svg {...props} fill="currentColor" stroke="none">
          <path d="M8 .5C3.85.5.5 3.85.5 8c0 3.3 2.14 6.1 5.1 7.09.37.07.51-.16.51-.36 0-.18-.01-.65-.01-1.28-2.08.45-2.52-1-2.52-1-.34-.86-.83-1.09-.83-1.09-.68-.46.05-.45.05-.45.75.05 1.15.77 1.15.77.67 1.14 1.75.81 2.18.62.07-.48.26-.81.48-1-1.66-.19-3.41-.83-3.41-3.7 0-.82.29-1.49.77-2.01-.08-.19-.33-.95.07-1.99 0 0 .63-.2 2.06.77.6-.17 1.24-.25 1.87-.25.64 0 1.27.08 1.87.25 1.43-.97 2.06-.77 2.06-.77.41 1.04.15 1.8.07 1.99.48.52.77 1.19.77 2.01 0 2.88-1.75 3.51-3.42 3.69.27.23.51.69.51 1.39 0 1-.01 1.81-.01 2.06 0 .2.14.43.51.36C13.36 14.1 15.5 11.3 15.5 8c0-4.15-3.35-7.5-7.5-7.5z" />
        </svg>
      );
    case "copy":
      return (
        <svg {...props}>
          <rect x="5" y="5" width="9" height="9" rx="1" />
          <path d="M3 11V3a1 1 0 0 1 1-1h7" />
        </svg>
      );
    case "check":
      return (
        <svg {...props}>
          <path d="M3 8.5l3 3 7-7" />
        </svg>
      );
    case "close":
      return (
        <svg {...props}>
          <path d="M3 3l10 10M13 3 3 13" />
        </svg>
      );
    case "share":
      return (
        <svg {...props}>
          <circle cx="3.5" cy="8" r="1.5" />
          <circle cx="12.5" cy="3.5" r="1.5" />
          <circle cx="12.5" cy="12.5" r="1.5" />
          <path d="M5 7l6-3M5 9l6 3" />
        </svg>
      );
    case "down":
      return (
        <svg {...props}>
          <path d="M4 6l4 4 4-4" />
        </svg>
      );
    case "grid":
      return (
        <svg {...props}>
          <rect x="2" y="2" width="5" height="5" />
          <rect x="9" y="2" width="5" height="5" />
          <rect x="2" y="9" width="5" height="5" />
          <rect x="9" y="9" width="5" height="5" />
        </svg>
      );
    case "list":
      return (
        <svg {...props}>
          <path d="M3 4h10M3 8h10M3 12h10" />
        </svg>
      );
    case "trend":
      return (
        <svg {...props}>
          <path d="M2 11l4-4 3 3 5-6M9 4h4v4" />
        </svg>
      );
    case "x":
      return (
        <svg {...props} width={size * 0.85} height={size * 0.85}>
          <path d="M3.5 3.5l9 9M12.5 3.5l-9 9" />
        </svg>
      );
    default:
      return null;
  }
}
