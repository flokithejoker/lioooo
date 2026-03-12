import { useState } from "react";

import { globalCss, theme } from "./design";
import { NewRequestPage } from "./pages/NewRequestPage";
import { RequestOverviewPage } from "./pages/RequestOverviewPage";

const PAGES = [
  {
    id: "new-request",
    label: "New Request",
    icon: PlusIcon,
    component: NewRequestPage,
  },
  {
    id: "request-overview",
    label: "Request Overview",
    component: RequestOverviewPage,
  },
];

const SIDEBAR_STYLE = {
  width: theme.sidebarWidth,
  minHeight: "100vh",
  padding: theme.space.page,
  background: "rgba(255, 255, 255, 0.88)",
  borderRight: `1px solid ${theme.color.border}`,
  backdropFilter: "blur(16px)",
};

const CONTENT_STYLE = {
  padding: theme.space.page,
  display: "flex",
  flexDirection: "column",
  gap: theme.space.section,
};

export function App() {
  const [activePage, setActivePage] = useState("new-request");
  const activePageConfig = PAGES.find((page) => page.id === activePage) ?? PAGES[0];
  const ActivePage = activePageConfig.component;

  return (
    <>
      <style>{globalCss}</style>
      <div
        className="app-shell"
        style={{
          display: "grid",
          gridTemplateColumns: `${theme.sidebarWidth} minmax(0, 1fr)`,
          minHeight: "100vh",
        }}
      >
        <aside className="sidebar" style={SIDEBAR_STYLE}>
          <div style={{ display: "grid", gap: "28px" }}>
            <div style={{ display: "grid", gap: "10px" }}>
              <div style={{ font: theme.font.heading, color: theme.color.text }}>
                Lio
              </div>
              <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
                Procurement made easy
              </div>
              <div
                aria-hidden="true"
                style={{
                  width: "36px",
                  height: "1px",
                  background: theme.color.borderStrong,
                }}
              />
            </div>

            <nav
              className="sidebar-nav"
              style={{ display: "flex", flexDirection: "column", gap: "10px" }}
            >
              {PAGES.map((page) => {
                const isActive = activePage === page.id;
                const Icon = page.icon;

                return (
                  <button
                    key={page.id}
                    type="button"
                    className="nav-button"
                    onClick={() => setActivePage(page.id)}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: Icon ? "12px" : "0",
                      padding: "12px 14px",
                      borderRadius: theme.radius.medium,
                      background: isActive ? theme.color.accentSoft : "transparent",
                      color: isActive ? theme.color.accentText : theme.color.textMuted,
                      border: `1px solid ${
                        isActive ? "rgba(37, 99, 235, 0.12)" : "transparent"
                      }`,
                      boxShadow: isActive ? theme.shadow.subtle : "none",
                    }}
                  >
                    {Icon ? <Icon /> : null}
                    <span style={{ font: theme.font.nav }}>{page.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>
        </aside>

        <main style={CONTENT_STYLE}>
          <ActivePage />
        </main>
      </div>
    </>
  );
}

function PlusIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 5v14M5 12h14"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
