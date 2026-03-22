import { useState } from "react";
import type { ReactNode } from "react";
import Sidebar from "./Sidebar";
import Header from "./Header";
import type { Breadcrumb } from "./Header";

interface MainLayoutProps {
  children: ReactNode;
  /** Page title displayed in the header */
  title: string;
  breadcrumbs?: Breadcrumb[];
  onRefresh?: () => void;
  isRefreshing?: boolean;
}

function MainLayout({
  children,
  title,
  breadcrumbs,
  onRefresh,
  isRefreshing,
}: MainLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    // Full viewport shell — gradient bg is set on body via global.css
    <div className="min-h-screen text-slate-200 flex">
      {/* ---------------------------------------------------------------- */}
      {/* Sidebar                                                           */}
      {/* On mobile:  off-canvas drawer (controlled by sidebarOpen)        */}
      {/* On tablet:  always-visible, icon-only (64px)                    */}
      {/* On desktop: always-visible, full width (256px)                  */}
      {/* ---------------------------------------------------------------- */}
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      {/* ---------------------------------------------------------------- */}
      {/* Main content area                                                 */}
      {/* Left margin accounts for sidebar width at each breakpoint        */}
      {/* ---------------------------------------------------------------- */}
      <div className="flex flex-col flex-1 min-w-0 sm:ml-16 lg:ml-64">
        <Header
          title={title}
          breadcrumbs={breadcrumbs}
          onRefresh={onRefresh}
          isRefreshing={isRefreshing}
          onMenuOpen={() => setSidebarOpen(true)}
        />

        {/* Page body */}
        <main className="flex-1 overflow-auto p-4 sm:p-6">
          {children}
        </main>
      </div>
    </div>
  );
}

export default MainLayout;
export type { MainLayoutProps };
