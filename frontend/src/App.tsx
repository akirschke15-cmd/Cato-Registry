import { Routes, Route, Navigate } from "react-router-dom";
import MainLayout from "./components/layout/MainLayout";
import DashboardPage from "./pages/DashboardPage";
import WorkstreamListPage from "./pages/WorkstreamListPage";
import WorkstreamDetailPage from "./pages/WorkstreamDetailPage";
import SettingsPage from "./pages/SettingsPage";
import LoginPage from "./pages/LoginPage";
import NotFoundPage from "./pages/NotFoundPage";

function App() {
  return (
    <Routes>
      {/* ---------------------------------------------------------------- */}
      {/* Unauthenticated routes — no sidebar layout                       */}
      {/* ---------------------------------------------------------------- */}
      <Route path="/login" element={<LoginPage />} />

      {/* ---------------------------------------------------------------- */}
      {/* Protected routes — wrapped in MainLayout                         */}
      {/* Auth guard will be added in Task 007 (SSO integration)          */}
      {/* ---------------------------------------------------------------- */}
      <Route
        path="/dashboard"
        element={
          <MainLayout
            title="Dashboard"
            breadcrumbs={[{ label: "Dashboard" }]}
          >
            <DashboardPage />
          </MainLayout>
        }
      />

      <Route
        path="/workstreams"
        element={
          <MainLayout
            title="Workstreams"
            breadcrumbs={[
              { label: "Dashboard", href: "/dashboard" },
              { label: "Workstreams" },
            ]}
          >
            <WorkstreamListPage />
          </MainLayout>
        }
      />

      <Route
        path="/workstreams/:id"
        element={
          <MainLayout
            title="Workstream Detail"
            breadcrumbs={[
              { label: "Dashboard", href: "/dashboard" },
              { label: "Workstreams", href: "/workstreams" },
              { label: "Detail" },
            ]}
          >
            <WorkstreamDetailPage />
          </MainLayout>
        }
      />

      <Route
        path="/settings"
        element={
          <MainLayout
            title="Settings"
            breadcrumbs={[
              { label: "Dashboard", href: "/dashboard" },
              { label: "Settings" },
            ]}
          >
            <SettingsPage />
          </MainLayout>
        }
      />

      {/* Root redirect */}
      <Route path="/" element={<Navigate to="/dashboard" replace />} />

      {/* 404 — no layout so broken routes are obvious */}
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;
