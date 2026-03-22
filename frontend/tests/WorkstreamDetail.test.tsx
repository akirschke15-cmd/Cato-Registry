import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import WorkstreamDetailPage from "../src/pages/WorkstreamDetailPage";
import type {
  Workstream,
  StatusEntry,
  Milestone,
  RiskFlag,
} from "../src/types/workstream";

// ---------------------------------------------------------------------------
// Mock useWorkstreamDetail so tests control the data layer.
// ---------------------------------------------------------------------------
vi.mock("../src/hooks/useWorkstreamDetail", () => ({
  useWorkstreamDetail: vi.fn(),
}));

import { useWorkstreamDetail } from "../src/hooks/useWorkstreamDetail";

const mockUseWorkstreamDetail = useWorkstreamDetail as ReturnType<typeof vi.fn>;

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

const WORKSTREAM: Workstream = {
  id: "ws-001",
  name: "Change Management",
  description: "Organizational readiness and stakeholder engagement.",
  owner_id: "u-001",
  status: "active",
  phase: "Planning",
  start_date: "2026-01-06",
  target_completion_date: "2026-06-30",
  actual_completion_date: null,
  current_health: "green",
  created_at: "2026-01-06T08:00:00Z",
  updated_at: "2026-03-18T14:22:00Z",
};

const STATUS_ENTRIES: StatusEntry[] = [
  {
    id: "se-001",
    workstream_id: "ws-001",
    summary: "Completed stakeholder mapping.",
    details: null,
    status_at: "2026-03-18T14:22:00Z",
    progress_percentage: 68,
    blockers: ["Exec sponsor availability"],
    next_steps: ["Schedule call"],
    created_by_id: "u-001",
    created_at: "2026-03-18T14:22:00Z",
  },
];

const MILESTONES: Milestone[] = [
  {
    id: "ms-001",
    workstream_id: "ws-001",
    title: "Stakeholder Map Approved",
    description: "All stakeholders identified.",
    status: "complete",
    target_date: "2026-02-28",
    actual_completion_date: "2026-02-26",
    priority: "high",
    dependencies: [],
    created_at: "2026-01-10T08:00:00Z",
  },
  {
    id: "ms-002",
    workstream_id: "ws-001",
    title: "Training Module v1 Draft",
    description: "First draft of training content.",
    status: "in_progress",
    target_date: "2026-04-15",
    actual_completion_date: null,
    priority: "critical",
    dependencies: ["ms-001"],
    created_at: "2026-01-10T08:00:00Z",
  },
];

const RISKS: RiskFlag[] = [
  {
    id: "rf-001",
    workstream_id: "ws-001",
    risk_type: "resource_gap",
    severity: "high",
    title: "Change lead bandwidth at capacity",
    description: "Primary lead is over-allocated.",
    mitigation_plan: "Escalate to program manager.",
    is_active: true,
    detected_by: "manual",
    flagged_by_id: "u-001",
    resolved_at: null,
    created_at: "2026-03-15T09:00:00Z",
  },
];

const HOOK_DATA_LOADED = {
  workstream: WORKSTREAM,
  statusEntries: STATUS_ENTRIES,
  milestones: MILESTONES,
  risks: RISKS,
  loading: false,
  error: null,
  refetch: vi.fn(),
};

const HOOK_DATA_LOADING = {
  workstream: null,
  statusEntries: [],
  milestones: [],
  risks: [],
  loading: true,
  error: null,
  refetch: vi.fn(),
};

const HOOK_DATA_ERROR = {
  workstream: null,
  statusEntries: [],
  milestones: [],
  risks: [],
  loading: false,
  error: "Network error: failed to fetch",
  refetch: vi.fn(),
};

// ---------------------------------------------------------------------------
// Render helpers
// ---------------------------------------------------------------------------

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/workstreams/ws-001"]}>
      <Routes>
        <Route path="/workstreams/:id" element={<WorkstreamDetailPage />} />
      </Routes>
    </MemoryRouter>
  );
}

// ---------------------------------------------------------------------------
// Cleanup
// ---------------------------------------------------------------------------

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  vi.resetAllMocks();
});

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

describe("WorkstreamDetailPage", () => {
  describe("loading state", () => {
    it("renders loading skeleton while data is fetching", () => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADING);

      renderPage();

      expect(
        screen.getByLabelText("Loading workstream detail")
      ).toBeInTheDocument();
    });

    it("does not render workstream name while loading", () => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADING);

      renderPage();

      expect(screen.queryByText("Change Management")).not.toBeInTheDocument();
    });
  });

  describe("error state", () => {
    it("renders error message when hook returns an error", () => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_ERROR);

      renderPage();

      expect(screen.getByText("Something went wrong")).toBeInTheDocument();
      expect(
        screen.getByText("Network error: failed to fetch")
      ).toBeInTheDocument();
    });

    it("renders a back button on error state", () => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_ERROR);

      renderPage();

      expect(
        screen.getByRole("button", { name: /back to workstreams/i })
      ).toBeInTheDocument();
    });
  });

  describe("loaded state", () => {
    beforeEach(() => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADED);
    });

    it("renders the workstream name", () => {
      renderPage();
      expect(screen.getByText("Change Management")).toBeInTheDocument();
    });

    it("renders the workstream status badge", () => {
      renderPage();
      expect(screen.getByText("Active")).toBeInTheDocument();
    });

    it("renders the Update Status button", () => {
      renderPage();
      expect(
        screen.getByRole("button", { name: /update status/i })
      ).toBeInTheDocument();
    });

    it("renders all five tabs", () => {
      renderPage();

      expect(screen.getByRole("tab", { name: "Overview" })).toBeInTheDocument();
      expect(
        screen.getByRole("tab", { name: "Milestones" })
      ).toBeInTheDocument();
      expect(screen.getByRole("tab", { name: "Risks" })).toBeInTheDocument();
      expect(
        screen.getByRole("tab", { name: "Status History" })
      ).toBeInTheDocument();
      expect(
        screen.getByRole("tab", { name: "AI Insights" })
      ).toBeInTheDocument();
    });

    it("shows overview tab content by default", () => {
      renderPage();

      // Overview shows progress section
      expect(screen.getByText("Overall Progress")).toBeInTheDocument();
    });
  });

  describe("tab switching", () => {
    beforeEach(() => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADED);
    });

    it("switches to milestones tab when clicked", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Milestones" }));

      await waitFor(() => {
        expect(screen.getByRole("table", { name: "Milestones" })).toBeInTheDocument();
      });
    });

    it("switches to risks tab when clicked", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Risks" }));

      await waitFor(() => {
        // Risk list renders a region when there are risks
        expect(screen.getByLabelText("Risk list")).toBeInTheDocument();
      });
    });

    it("switches to status history tab when clicked", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Status History" }));

      await waitFor(() => {
        expect(
          screen.getByLabelText("Status history timeline")
        ).toBeInTheDocument();
      });
    });

    it("switches to AI Insights tab when clicked", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "AI Insights" }));

      await waitFor(() => {
        expect(screen.getByText("AI-Assisted Analysis")).toBeInTheDocument();
      });
    });

    it("marks the active tab with aria-selected", async () => {
      const user = userEvent.setup();
      renderPage();

      const milestonesTab = screen.getByRole("tab", { name: "Milestones" });
      expect(milestonesTab).toHaveAttribute("aria-selected", "false");

      await user.click(milestonesTab);

      await waitFor(() => {
        expect(milestonesTab).toHaveAttribute("aria-selected", "true");
      });
    });
  });

  describe("milestones list", () => {
    beforeEach(() => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADED);
    });

    it("renders milestone titles in the milestones tab", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Milestones" }));

      await waitFor(() => {
        expect(
          screen.getByText("Stakeholder Map Approved")
        ).toBeInTheDocument();
        expect(screen.getByText("Training Module v1 Draft")).toBeInTheDocument();
      });
    });

    it("renders milestone status badges", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Milestones" }));

      await waitFor(() => {
        expect(screen.getByText("Complete")).toBeInTheDocument();
        expect(screen.getByText("In Progress")).toBeInTheDocument();
      });
    });

    it("renders empty state when there are no milestones", async () => {
      mockUseWorkstreamDetail.mockReturnValue({
        ...HOOK_DATA_LOADED,
        milestones: [],
      });

      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Milestones" }));

      await waitFor(() => {
        expect(screen.getByText("No milestones yet")).toBeInTheDocument();
      });
    });
  });

  describe("risk list", () => {
    beforeEach(() => {
      mockUseWorkstreamDetail.mockReturnValue(HOOK_DATA_LOADED);
    });

    it("renders risk titles in the risks tab", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Risks" }));

      await waitFor(() => {
        expect(
          screen.getByText("Change lead bandwidth at capacity")
        ).toBeInTheDocument();
      });
    });

    it("renders severity badge for each risk", async () => {
      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Risks" }));

      await waitFor(() => {
        expect(screen.getByText("High")).toBeInTheDocument();
      });
    });

    it("renders no-active-risks empty state when risks array is empty", async () => {
      mockUseWorkstreamDetail.mockReturnValue({
        ...HOOK_DATA_LOADED,
        risks: [],
      });

      const user = userEvent.setup();
      renderPage();

      await user.click(screen.getByRole("tab", { name: "Risks" }));

      await waitFor(() => {
        expect(screen.getByText("No active risks")).toBeInTheDocument();
      });
    });
  });
});
