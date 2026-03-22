import { render, screen, within } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import { describe, it, expect } from "vitest";
import MainLayout from "../src/components/layout/MainLayout";

// Wrap in BrowserRouter because Sidebar uses NavLink and Header uses Link
function renderWithRouter(ui: React.ReactElement) {
  return render(<BrowserRouter>{ui}</BrowserRouter>);
}

describe("MainLayout", () => {
  it("renders sidebar with navigation links", () => {
    renderWithRouter(
      <MainLayout title="Test Page">
        <div>child content</div>
      </MainLayout>
    );

    expect(screen.getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Workstreams" })
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Settings" })).toBeInTheDocument();
  });

  it("renders children content inside the main area", () => {
    renderWithRouter(
      <MainLayout title="Test Page">
        <div>unique child content</div>
      </MainLayout>
    );

    expect(screen.getByText("unique child content")).toBeInTheDocument();
  });

  it("displays the page title in the header", () => {
    renderWithRouter(
      <MainLayout title="Waypoint Dashboard">
        <div>content</div>
      </MainLayout>
    );

    expect(
      screen.getByRole("heading", { name: "Waypoint Dashboard" })
    ).toBeInTheDocument();
  });

  it("renders breadcrumbs when provided", () => {
    renderWithRouter(
      <MainLayout
        title="Settings"
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Settings" },
        ]}
      >
        <div>content</div>
      </MainLayout>
    );

    const breadcrumbNav = screen.getByRole("navigation", { name: "Breadcrumb" });
    expect(breadcrumbNav).toBeInTheDocument();
    // Scope the query inside the breadcrumb nav to avoid collision with sidebar link
    expect(within(breadcrumbNav).getByRole("link", { name: "Dashboard" })).toBeInTheDocument();
    // Last breadcrumb has no href — rendered as plain text span
    expect(within(breadcrumbNav).getByText("Settings")).toBeInTheDocument();
  });

  it("renders the main navigation landmark", () => {
    renderWithRouter(
      <MainLayout title="Test Page">
        <div>content</div>
      </MainLayout>
    );

    expect(
      screen.getByRole("navigation", { name: "Main navigation" })
    ).toBeInTheDocument();
  });
});
