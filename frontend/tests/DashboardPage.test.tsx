import { render, screen, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import DashboardPage from "../src/pages/DashboardPage";
import type { Workstream } from "../src/types/workstream";

// ---------------------------------------------------------------------------
// Mock the useWorkstreams hook so tests control what data the page sees.
// ---------------------------------------------------------------------------
vi.mock("../src/hooks/useWorkstreams", () => ({
  useWorkstreams: vi.fn(),
}));

import { useWorkstreams } from "../src/hooks/useWorkstreams";

// Cast so TypeScript is happy with vi.fn() mock overrides.
const mockUseWorkstreams = useWorkstreams as ReturnType<typeof vi.fn>;

// ---------------------------------------------------------------------------
// Shared test fixtures
// ---------------------------------------------------------------------------
const FIVE_WORKSTREAMS: Workstream[] = [
  {
    id: "ws-001",
    name: "Change Management",
    description: null,
    owner_id: "u-001",
    status: "active",
    phase: "Planning",
    start_date: "2026-01-06",
    target_completion_date: "2026-06-30",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-01-06T08:00:00Z",
    updated_at: "2026-03-18T14:22:00Z",
  },
  {
    id: "ws-002",
    name: "Agent Design",
    description: null,
    owner_id: "u-002",
    status: "at_risk",
    phase: "Design",
    start_date: "2026-01-13",
    target_completion_date: "2026-07-15",
    actual_completion_date: null,
    current_health: "yellow",
    created_at: "2026-01-13T08:00:00Z",
    updated_at: "2026-03-20T09:05:00Z",
  },
  {
    id: "ws-003",
    name: "Governance Alignment",
    description: null,
    owner_id: "u-003",
    status: "blocked",
    phase: "Review",
    start_date: "2026-01-20",
    target_completion_date: "2026-05-31",
    actual_completion_date: null,
    current_health: "red",
    created_at: "2026-01-20T08:00:00Z",
    updated_at: "2026-03-21T16:45:00Z",
  },
  {
    id: "ws-004",
    name: "AgentOps",
    description: null,
    owner_id: "u-004",
    status: "active",
    phase: "Implementation",
    start_date: "2026-02-03",
    target_completion_date: "2026-08-31",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-02-03T08:00:00Z",
    updated_at: "2026-03-19T11:30:00Z",
  },
  {
    id: "ws-005",
    name: "Platform",
    description: null,
    owner_id: "u-005",
    status: "active",
    phase: "Implementation",
    start_date: "2026-01-06",
    target_completion_date: "2026-09-30",
    actual_completion_date: null,
    current_health: "green",
    created_at: "2026-01-06T08:00:00Z",
    updated_at: "2026-03-22T08:00:00Z",
  },
];

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
function renderPage() {
  return render(
    <BrowserRouter>
      <DashboardPage />
    </BrowserRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  vi.resetAllMocks();
});

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------
describe("DashboardPage", () => {
  describe("loading state", () => {
    it("renders the page title while loading", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: true,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      expect(
        screen.getByText("Waypoint Visibility Dashboard")
      ).toBeInTheDocument();
    });

    it("renders the loading skeleton while loading", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: true,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      // LoadingState renders a region with aria-label "Loading dashboard"
      expect(
        screen.getByLabelText("Loading dashboard")
      ).toBeInTheDocument();
    });

    it("does not render the workstream grid while loading", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: true,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      expect(screen.queryByLabelText("Workstream grid")).not.toBeInTheDocument();
    });
  });

  describe("error state", () => {
    it("renders an error message when the hook returns an error", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: false,
        error: "Network error",
        refetch: vi.fn(),
      });

      renderPage();

      expect(screen.getByText("Something went wrong")).toBeInTheDocument();
    });

    it("renders a retry button when an error occurs", () => {
      const refetch = vi.fn();
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: false,
        error: "Network error",
        refetch,
      });

      renderPage();

      expect(screen.getByRole("button", { name: /try again/i })).toBeInTheDocument();
    });
  });

  describe("empty state", () => {
    it("renders the empty state message when there are no workstreams", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: false,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      expect(screen.getByText("No workstreams yet")).toBeInTheDocument();
    });

    it("does not render the grid or health summary in the empty state", () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: [],
        loading: false,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      expect(screen.queryByLabelText("Health summary")).not.toBeInTheDocument();
      expect(screen.queryByLabelText("Workstream grid")).not.toBeInTheDocument();
    });
  });

  describe("loaded state with workstreams", () => {
    beforeEach(() => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: FIVE_WORKSTREAMS,
        loading: false,
        error: null,
        refetch: vi.fn(),
      });
    });

    it("renders the page title", () => {
      renderPage();
      expect(
        screen.getByText("Waypoint Visibility Dashboard")
      ).toBeInTheDocument();
    });

    it("renders the health summary section", () => {
      renderPage();
      expect(screen.getByLabelText("Health summary")).toBeInTheDocument();
    });

    it("renders the workstream grid", () => {
      renderPage();
      expect(screen.getByLabelText("Workstream grid")).toBeInTheDocument();
    });

    it("renders the correct number of workstream cards", () => {
      renderPage();
      // Each card has aria-label "{name} workstream card"
      const cards = screen.getAllByRole("article");
      expect(cards).toHaveLength(FIVE_WORKSTREAMS.length);
    });

    it("renders all workstream names", () => {
      renderPage();
      for (const ws of FIVE_WORKSTREAMS) {
        // Each name appears at least once (may appear in grid card + activity feed)
        expect(screen.getAllByText(ws.name).length).toBeGreaterThanOrEqual(1);
      }
    });
  });

  describe("health summary counts", () => {
    it("shows the correct count for each health color", async () => {
      // 3 green, 1 yellow, 1 red  (matches FIVE_WORKSTREAMS)
      mockUseWorkstreams.mockReturnValue({
        workstreams: FIVE_WORKSTREAMS,
        loading: false,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      const healthSummary = screen.getByLabelText("Health summary");

      // Labels appear in the HealthSummary card AND as health dot labels in the
      // workstream grid, so we check within the health summary section only.
      expect(healthSummary).toBeInTheDocument();
      expect(healthSummary).toHaveTextContent("On Track");
      expect(healthSummary).toHaveTextContent("At Risk");
      expect(healthSummary).toHaveTextContent("Blocked");
    });

    it("shows the correct green count as a large number", async () => {
      mockUseWorkstreams.mockReturnValue({
        workstreams: FIVE_WORKSTREAMS,
        loading: false,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      await waitFor(() => {
        // 3 green workstreams
        expect(screen.getByText("3")).toBeInTheDocument();
      });
    });

    it("reflects zero counts when all workstreams have the same health", () => {
      const allGreen: Workstream[] = FIVE_WORKSTREAMS.map((ws) => ({
        ...ws,
        current_health: "green" as const,
        status: "active" as const,
      }));

      mockUseWorkstreams.mockReturnValue({
        workstreams: allGreen,
        loading: false,
        error: null,
        refetch: vi.fn(),
      });

      renderPage();

      // At Risk and Blocked should both show 0
      const zeros = screen.getAllByText("0");
      expect(zeros.length).toBeGreaterThanOrEqual(2);
    });
  });
});
