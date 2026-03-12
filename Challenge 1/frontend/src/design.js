export const theme = {
  sidebarWidth: "240px",
  radius: {
    large: "20px",
    medium: "14px",
    small: "10px",
  },
  shadow: {
    card: "0 10px 30px rgba(15, 23, 42, 0.06)",
    subtle: "0 1px 2px rgba(15, 23, 42, 0.05)",
  },
  space: {
    page: "32px",
    section: "24px",
    field: "16px",
    compact: "12px",
    xs: "8px",
  },
  font: {
    family:
      'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    heading: "600 20px/1.2 Inter, ui-sans-serif, system-ui, sans-serif",
    body: "400 14px/1.5 Inter, ui-sans-serif, system-ui, sans-serif",
    label: "500 13px/1.4 Inter, ui-sans-serif, system-ui, sans-serif",
    nav: "500 14px/1.4 Inter, ui-sans-serif, system-ui, sans-serif",
  },
  color: {
    bg: "#f8fafc",
    surface: "#ffffff",
    surfaceMuted: "#f8fafc",
    surfaceElevated: "#f1f5f9",
    border: "#e2e8f0",
    borderStrong: "#cbd5e1",
    text: "#0f172a",
    textMuted: "#64748b",
    accent: "#2563eb",
    accentSoft: "#dbeafe",
    accentText: "#1d4ed8",
    success: "#15803d",
    successSoft: "#dcfce7",
    warning: "#b45309",
    warningSoft: "#fef3c7",
    neutral: "#475569",
    neutralSoft: "#e2e8f0",
    danger: "#b91c1c",
    dangerSoft: "#fee2e2",
  },
};

export const globalCss = `
  :root {
    color-scheme: light;
    font-family: ${theme.font.family};
    background: ${theme.color.bg};
    color: ${theme.color.text};
  }

  * {
    box-sizing: border-box;
  }

  html, body, #root {
    min-height: 100%;
    margin: 0;
  }

  body {
    background:
      radial-gradient(circle at top left, rgba(37, 99, 235, 0.08), transparent 28%),
      linear-gradient(180deg, #ffffff 0%, ${theme.color.bg} 100%);
  }

  button, input, textarea, select {
    font: inherit;
  }

  button {
    cursor: pointer;
    border: none;
    background: none;
  }

  .overview-list-row-clickable:hover {
    background: ${theme.color.surfaceMuted};
  }

  input, textarea, select {
    width: 100%;
    border: 1px solid ${theme.color.border};
    border-radius: ${theme.radius.small};
    background: ${theme.color.surface};
    min-height: 40px;
    padding: 8px 12px;
    color: ${theme.color.text};
    transition: border-color 120ms ease, box-shadow 120ms ease;
  }

  input:focus, textarea:focus, select:focus {
    outline: none;
    border-color: ${theme.color.accent};
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
  }

  select:disabled {
    color: ${theme.color.textMuted};
    background: ${theme.color.surfaceMuted};
    cursor: not-allowed;
  }

  table {
    width: 100%;
    border-collapse: collapse;
  }

  @media (max-width: 920px) {
    .app-shell {
      grid-template-columns: 1fr !important;
    }

    .sidebar {
      position: sticky;
      top: 0;
      z-index: 5;
      width: 100%;
      min-height: auto !important;
      border-right: none !important;
      border-bottom: 1px solid ${theme.color.border};
    }

    .sidebar-nav {
      flex-direction: row;
      gap: 12px;
    }

    .nav-button {
      flex: 1;
    }
  }

  @media (max-width: 720px) {
    .page-grid {
      grid-template-columns: 1fr !important;
    }

    .detail-grid {
      grid-template-columns: 1fr !important;
    }

    .stack-two-fields {
      grid-template-columns: 1fr !important;
    }

    .mobile-field-label {
      display: block !important;
    }

    .order-line-head {
      display: none;
    }

    .order-line-row {
      grid-template-columns: 1fr !important;
      border: 1px solid ${theme.color.border};
      border-radius: ${theme.radius.medium};
      padding: 14px;
      background: ${theme.color.surface};
    }
  }

  @media (max-width: 1100px) {
    .overview-panels {
      flex-direction: column !important;
    }

    .overview-list-panel {
      width: 100% !important;
      border-right: none !important;
      border-bottom: 1px solid ${theme.color.border};
    }

    .overview-detail-panel {
      max-width: 100% !important;
      opacity: 1 !important;
      transform: none !important;
      pointer-events: auto !important;
    }
  }

  @media (max-width: 820px) {
    .overview-list-row-full {
      grid-template-columns: minmax(0, 1.8fr) minmax(0, 1.2fr) 110px 110px !important;
    }

    .overview-list-row-full > :nth-child(3),
    .overview-list-row-full > :nth-child(4) {
      display: none;
    }

    .overview-detail-values {
      grid-template-columns: 1fr !important;
    }

    .overview-order-lines-head,
    .overview-order-lines-row {
      grid-template-columns: minmax(0, 1.6fr) 60px 80px 100px 100px !important;
    }
  }
`;
