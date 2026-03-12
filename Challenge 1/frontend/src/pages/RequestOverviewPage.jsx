import { useEffect, useMemo, useState } from "react";

import { theme } from "../design";

const CARD_STYLE = {
  background: theme.color.surface,
  border: `1px solid ${theme.color.border}`,
  borderRadius: theme.radius.large,
  boxShadow: theme.shadow.card,
  overflow: "hidden",
};

const STATUS_FLOW = ["Open", "In Progress", "Closed"];

const currencyFormatter = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "EUR",
});

const dateFormatter = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
});

const dateTimeFormatter = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  hour: "numeric",
  minute: "2-digit",
});

export function RequestOverviewPage() {
  const [requests, setRequests] = useState([]);
  const [requestDetailsById, setRequestDetailsById] = useState({});
  const [selectedRequestId, setSelectedRequestId] = useState(null);
  const [activeTab, setActiveTab] = useState("details");
  const [isLoadingList, setIsLoadingList] = useState(true);
  const [isLoadingDetail, setIsLoadingDetail] = useState(false);
  const [isUpdatingStatus, setIsUpdatingStatus] = useState(false);
  const [listError, setListError] = useState("");
  const [detailError, setDetailError] = useState("");
  const [statusError, setStatusError] = useState("");

  const selectedRequest = selectedRequestId === null ? null : requestDetailsById[selectedRequestId] ?? null;
  const isSplitView = selectedRequestId !== null;

  useEffect(() => {
    let cancelled = false;

    async function loadRequests() {
      setIsLoadingList(true);
      setListError("");

      try {
        const response = await fetch("/api/requests");
        const body = await response.json();
        if (!response.ok) {
          throw new Error(body.detail || "Failed to load requests.");
        }
        if (!cancelled) {
          setRequests(body.data ?? []);
        }
      } catch (loadError) {
        if (!cancelled) {
          setListError(loadError instanceof Error ? loadError.message : "Failed to load requests.");
        }
      } finally {
        if (!cancelled) {
          setIsLoadingList(false);
        }
      }
    }

    loadRequests();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (selectedRequestId === null || requestDetailsById[selectedRequestId]) {
      return;
    }

    let cancelled = false;

    async function loadRequestDetail() {
      setIsLoadingDetail(true);
      setDetailError("");

      try {
        const response = await fetch(`/api/requests/${selectedRequestId}`);
        const body = await response.json();
        if (!response.ok) {
          throw new Error(body.detail || "Failed to load request details.");
        }
        if (!cancelled) {
          setRequestDetailsById((current) => ({
            ...current,
            [selectedRequestId]: body.data,
          }));
        }
      } catch (loadError) {
        if (!cancelled) {
          setDetailError(
            loadError instanceof Error ? loadError.message : "Failed to load request details.",
          );
        }
      } finally {
        if (!cancelled) {
          setIsLoadingDetail(false);
        }
      }
    }

    loadRequestDetail();
    return () => {
      cancelled = true;
    };
  }, [requestDetailsById, selectedRequestId]);

  function selectRequest(requestId) {
    setSelectedRequestId(requestId);
    setActiveTab("details");
    setDetailError("");
    setStatusError("");
  }

  function closeSplitView() {
    setSelectedRequestId(null);
    setActiveTab("details");
    setDetailError("");
    setStatusError("");
  }

  async function handleStatusChange(nextStatus) {
    if (!selectedRequestId || !selectedRequest || nextStatus === selectedRequest.current_status) {
      return;
    }

    setIsUpdatingStatus(true);
    setStatusError("");

    try {
      const response = await fetch(`/api/requests/${selectedRequestId}/status`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status: nextStatus }),
      });

      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.detail || "Failed to update request status.");
      }

      const updatedAt = body.data.updated_at;

      setRequests((current) =>
        current.map((request) =>
          request.id === selectedRequestId
            ? { ...request, current_status: nextStatus }
            : request,
        ),
      );

      setRequestDetailsById((current) => {
        const existing = current[selectedRequestId];
        if (!existing) {
          return current;
        }

        return {
          ...current,
          [selectedRequestId]: {
            ...existing,
            current_status: nextStatus,
            updated_at: updatedAt,
            status_history: [
              ...(existing.status_history ?? []),
              { status: nextStatus, created_at: updatedAt },
            ],
          },
        };
      });
    } catch (updateError) {
      setStatusError(
        updateError instanceof Error ? updateError.message : "Failed to update request status.",
      );
    } finally {
      setIsUpdatingStatus(false);
    }
  }

  return (
    <>
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: "16px",
          flexWrap: "wrap",
        }}
      >
        <div style={{ display: "grid", gap: "8px" }}>
          <div style={{ font: theme.font.heading, color: theme.color.text }}>
            Request Overview
          </div>
          <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
            Review submitted requests, inspect details, and follow their status timeline.
          </div>
        </div>
      </header>

      <section style={CARD_STYLE}>
        <div
          className="overview-panels"
          style={{
            display: "flex",
            minHeight: isSplitView ? "640px" : "auto",
          }}
        >
          <div
            className="overview-list-panel"
            style={{
              width: isSplitView ? "300px" : "100%",
              flex: isSplitView ? "0 0 300px" : "1 1 auto",
              minWidth: isSplitView ? "300px" : 0,
              transition: "width 200ms ease",
              borderRight: isSplitView ? `1px solid ${theme.color.border}` : "none",
              background: isSplitView ? theme.color.surfaceMuted : theme.color.surface,
              overflow: "hidden",
            }}
          >
            {isSplitView ? (
              <CollapsedRequestList
                requests={requests}
                selectedRequestId={selectedRequestId}
                onSelect={selectRequest}
                onBack={closeSplitView}
              />
            ) : (
              <FullRequestList
                requests={requests}
                isLoading={isLoadingList}
                error={listError}
                onSelect={selectRequest}
              />
            )}
          </div>

          <div
            className="overview-detail-panel"
            style={{
              flex: isSplitView ? "1 1 0" : "0 0 0px",
              width: isSplitView ? "0px" : "0px",
              maxWidth: isSplitView ? "100%" : "0px",
              minWidth: 0,
              opacity: isSplitView ? 1 : 0,
              transform: isSplitView ? "translateX(0)" : "translateX(20px)",
              transition: "opacity 200ms ease, transform 200ms ease, max-width 200ms ease",
              overflow: "hidden",
              pointerEvents: isSplitView ? "auto" : "none",
              background: theme.color.surface,
            }}
          >
            {isSplitView ? (
              <RequestDetailPanel
                activeTab={activeTab}
                error={detailError}
                isLoading={isLoadingDetail && !selectedRequest}
                isUpdatingStatus={isUpdatingStatus}
                onTabChange={setActiveTab}
                onStatusChange={handleStatusChange}
                request={selectedRequest}
                statusError={statusError}
              />
            ) : null}
          </div>
        </div>
      </section>
    </>
  );
}

function FullRequestList({ requests, isLoading, error, onSelect }) {
  if (isLoading) {
    return <PanelMessage title="Loading requests" body="Fetching submitted requests from the database." />;
  }

  if (error) {
    return <PanelMessage title="Could not load requests" body={error} tone="danger" />;
  }

  if (requests.length === 0) {
    return (
      <PanelMessage
        title="No requests yet"
        body="Submitted requests will appear here once the first procurement request is created."
      />
    );
  }

  return (
    <div style={{ display: "grid", alignContent: "start" }}>
      <div
        className="overview-list-row-full"
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 2.2fr) minmax(0, 1.4fr) minmax(0, 1.2fr) 140px 120px 140px",
          gap: "12px",
          alignItems: "center",
          minHeight: "40px",
          padding: "8px 16px",
          borderBottom: `1px solid ${theme.color.border}`,
          color: theme.color.textMuted,
          font: theme.font.label,
          background: theme.color.surfaceMuted,
        }}
      >
        <span>Title</span>
        <span>Vendor</span>
        <span>Department</span>
        <span>Total Cost (excl. VAT)</span>
        <span>Status</span>
        <span>Date Created</span>
      </div>

      <div style={{ display: "grid", alignContent: "start" }}>
        {requests.map((request) => (
          <button
            key={request.id}
            type="button"
            onClick={() => onSelect(request.id)}
            className="overview-list-row-full overview-list-row-clickable"
            style={{
              display: "grid",
              gridTemplateColumns: "minmax(0, 2.2fr) minmax(0, 1.4fr) minmax(0, 1.2fr) 140px 120px 140px",
              gap: "12px",
              alignItems: "center",
              minHeight: "52px",
              padding: "12px 16px",
              textAlign: "left",
              borderBottom: `1px solid ${theme.color.border}`,
              color: theme.color.text,
              transition: "background 120ms ease",
              cursor: "pointer",
            }}
          >
            <span style={truncateStyle()}>{request.title}</span>
            <span style={truncateStyle()}>{request.vendor_name}</span>
            <span style={truncateStyle()}>{request.department || "—"}</span>
            <span>{formatMoney(request.total_cost)}</span>
            <StatusPill status={request.current_status} />
            <span>{formatDate(request.created_at)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function CollapsedRequestList({ onBack, onSelect, requests, selectedRequestId }) {
  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-start",
        alignItems: "stretch",
        height: "100%",
        minHeight: 0,
        background: theme.color.surfaceMuted,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "10px",
          flex: "0 0 auto",
          minHeight: "44px",
          padding: "8px 16px",
          borderBottom: `1px solid ${theme.color.border}`,
          background: theme.color.surface,
          position: "sticky",
          top: 0,
          zIndex: 1,
        }}
      >
        <button
          type="button"
          onClick={onBack}
          aria-label="Back to request list"
          style={{
            width: "24px",
            height: "24px",
            display: "grid",
            placeItems: "center",
            borderRadius: "999px",
            background: theme.color.surfaceMuted,
            color: theme.color.textMuted,
          }}
        >
          <BackIcon />
        </button>
        <div style={{ font: theme.font.label, color: theme.color.text }}>Requests</div>
      </div>

      <div
        style={{
          display: "grid",
          alignContent: "start",
          alignItems: "start",
          justifyItems: "stretch",
          flex: "1 1 auto",
          minHeight: 0,
          overflowY: "auto",
        }}
      >
        {requests.map((request) => {
          const isSelected = request.id === selectedRequestId;

          return (
            <button
              key={request.id}
              type="button"
              onClick={() => onSelect(request.id)}
              className="overview-list-row-compact overview-list-row-clickable"
              style={{
                display: "grid",
                gap: "6px",
                minHeight: "56px",
                width: "100%",
                padding: "12px 16px",
                textAlign: "left",
                borderBottom: `1px solid ${theme.color.border}`,
                borderLeft: isSelected ? `2px solid ${theme.color.accent}` : "2px solid transparent",
                background: isSelected ? theme.color.accentSoft : "transparent",
                cursor: "pointer",
              }}
            >
              <div style={{ ...truncateStyle(), font: theme.font.body, color: theme.color.text }}>
                {request.title}
              </div>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  font: theme.font.label,
                  color: theme.color.textMuted,
                }}
              >
                <StatusDot status={request.current_status} />
                <span>{request.current_status}</span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

function RequestDetailPanel({
  activeTab,
  error,
  isLoading,
  isUpdatingStatus,
  onTabChange,
  onStatusChange,
  request,
  statusError,
}) {
  const tabs = [
    { id: "details", label: "Details" },
    { id: "timeline", label: "Timeline" },
    { id: "pdf", label: "PDF" },
  ];

  const timelineSteps = useMemo(() => buildTimelineSteps(request?.status_history ?? []), [request]);

  if (isLoading) {
    return <PanelMessage title="Loading details" body="Fetching request details, order lines, and status history." />;
  }

  if (error) {
    return <PanelMessage title="Could not load request" body={error} tone="danger" />;
  }

  if (!request) {
    return <PanelMessage title="No request selected" body="Choose a request from the list to inspect it." />;
  }

  return (
    <div
      className="overview-detail-shell"
      style={{
        display: "grid",
        gridTemplateRows: "auto auto minmax(0, 1fr)",
        height: "100%",
        width: "100%",
        minWidth: 0,
        opacity: 1,
        transform: "translateX(0)",
        transition: "opacity 200ms ease, transform 200ms ease",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: "16px",
          minHeight: "60px",
          padding: "20px 24px 16px",
          borderBottom: `1px solid ${theme.color.border}`,
        }}
      >
        <div style={{ display: "grid", gap: "6px", minWidth: 0 }}>
          <div style={{ ...truncateStyle(), font: theme.font.heading, color: theme.color.text }}>
            {request.title}
          </div>
          <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
            {request.vendor_name}
          </div>
        </div>
        <StatusDropdown
          currentStatus={request.current_status}
          disabled={isUpdatingStatus}
          onSelect={onStatusChange}
        />
      </div>

      {statusError ? (
        <div
          style={{
            padding: "0 24px 12px",
            borderBottom: `1px solid ${theme.color.border}`,
            font: theme.font.label,
            color: theme.color.danger,
          }}
        >
          {statusError}
        </div>
      ) : null}

      <div
        style={{
          display: "flex",
          gap: "8px",
          padding: "12px 24px",
          borderBottom: `1px solid ${theme.color.border}`,
          minWidth: 0,
          overflow: "hidden",
        }}
      >
        {tabs.map((tab) => {
          const isActive = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onTabChange(tab.id)}
              style={{
                padding: "8px 12px",
                borderRadius: theme.radius.small,
                background: isActive ? theme.color.accentSoft : "transparent",
                color: isActive ? theme.color.accentText : theme.color.textMuted,
                font: theme.font.label,
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      <div style={{ minHeight: 0, minWidth: 0, overflow: "auto", padding: "24px" }}>
        {activeTab === "details" ? <RequestDetailsTab request={request} /> : null}
        {activeTab === "timeline" ? <RequestTimelineTab steps={timelineSteps} /> : null}
        {activeTab === "pdf" ? <RequestPdfTab request={request} /> : null}
      </div>
    </div>
  );
}

function RequestDetailsTab({ request }) {
  const detailItems = [
    { label: "Requestor", value: request.requestor_name },
    { label: "Department", value: request.department || "—" },
    { label: "Vendor", value: request.vendor_name },
    { label: "VAT ID", value: request.vendor_vat_id },
    { label: "Commodity", value: request.commodity_group },
    { label: "Category", value: request.commodity_category },
    { label: "Total Cost", value: formatMoney(request.total_cost_incl_vat ?? request.total_cost) },
    { label: "Total Cost (excl. VAT)", value: formatMoney(request.total_cost) },
    { label: "Status", value: request.current_status },
    { label: "Date Created", value: formatDateTime(request.created_at) },
  ];

  return (
    <div style={{ display: "grid", gap: "24px", width: "100%", minWidth: 0 }}>
      <div
        className="overview-detail-values"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
          gap: "16px 32px",
        }}
      >
        {detailItems.map((item) => (
          <div
            key={item.label}
            style={{
              display: "grid",
              gridTemplateColumns: "110px minmax(0, 1fr)",
              alignItems: "start",
              minHeight: "28px",
              gap: "12px",
            }}
          >
            <div style={{ font: theme.font.body, color: theme.color.textMuted }}>{item.label}</div>
            <div style={{ font: theme.font.body, color: theme.color.text }}>{item.value || "—"}</div>
          </div>
        ))}
      </div>

      <div style={{ display: "grid", gap: "8px" }}>
        <div style={{ font: theme.font.label, color: theme.color.textMuted }}>Terms</div>
        <div style={{ font: theme.font.body, color: theme.color.text }}>
          {request.terms || "—"}
        </div>
      </div>

      <div style={{ display: "grid", gap: "12px" }}>
        <div style={{ font: theme.font.heading }}>Order Lines</div>

        <div
          style={{
            border: `1px solid ${theme.color.border}`,
            borderRadius: theme.radius.medium,
            overflowX: "auto",
            overflowY: "hidden",
            minWidth: 0,
          }}
        >
          <div
            className="overview-order-lines-head"
            style={{
              display: "grid",
              gridTemplateColumns: "minmax(0, 2.2fr) 70px 90px 110px 110px",
              gap: "12px",
              padding: "12px 16px",
              background: theme.color.surfaceMuted,
              color: theme.color.textMuted,
              font: theme.font.label,
            }}
          >
            <span>Description</span>
            <span>Qty</span>
            <span>Unit</span>
            <span>Unit Price</span>
            <span>Total</span>
          </div>

          {request.order_lines.map((line) => (
            <div
              key={`${request.id}-${line.line_index}`}
              className="overview-order-lines-row"
              style={{
                display: "grid",
                gridTemplateColumns: "minmax(0, 2.2fr) 70px 90px 110px 110px",
                gap: "12px",
                padding: "12px 16px",
                borderTop: `1px solid ${theme.color.border}`,
                alignItems: "center",
                font: theme.font.body,
                color: theme.color.text,
              }}
            >
              <span style={truncateStyle()}>{line.description}</span>
              <span>{line.amount}</span>
              <span style={truncateStyle()}>{line.unit}</span>
              <span>{formatMoney(line.unit_price)}</span>
              <span>{formatMoney(line.total_price)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function RequestTimelineTab({ steps }) {
  return (
    <div style={{ display: "grid", gap: "4px", maxWidth: "360px", width: "100%", minWidth: 0 }}>
      {steps.map((step, index) => {
        const isLast = index === steps.length - 1;
        return (
          <div
            key={step.status}
            style={{
              display: "grid",
              gridTemplateColumns: "20px minmax(0, 1fr)",
              gap: "12px",
              alignItems: "start",
            }}
          >
            <div style={{ display: "grid", justifyItems: "center" }}>
              <div
                style={{
                  width: "12px",
                  height: "12px",
                  borderRadius: "999px",
                  background: step.completed ? theme.color.success : theme.color.surface,
                  border: `2px solid ${step.completed ? theme.color.success : theme.color.borderStrong}`,
                  marginTop: "4px",
                }}
              />
              {!isLast ? (
                <div
                  style={{
                    width: "2px",
                    minHeight: "34px",
                    background: step.completed ? theme.color.successSoft : theme.color.border,
                    marginTop: "6px",
                  }}
                />
              ) : null}
            </div>

            <div style={{ paddingBottom: isLast ? "0" : "10px" }}>
              <div style={{ font: theme.font.body, fontWeight: 600, color: theme.color.text }}>
                {step.status}
              </div>
              <div style={{ font: theme.font.label, color: theme.color.textMuted }}>
                {step.created_at ? formatTimelineDateTime(step.created_at) : "Pending"}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

function RequestPdfTab({ request }) {
  if (request.offer_document_url) {
    return (
      <object
        data={request.offer_document_url}
        type="application/pdf"
        style={{
          width: "100%",
          height: "100%",
          minHeight: "520px",
          border: `1px solid ${theme.color.border}`,
          borderRadius: theme.radius.medium,
          background: theme.color.surfaceMuted,
        }}
      >
        <div
          style={{
            minHeight: "320px",
            display: "grid",
            placeItems: "center",
            padding: "24px",
            textAlign: "center",
            gap: "12px",
            color: theme.color.textMuted,
          }}
        >
          <DocumentIcon />
          <div style={{ font: theme.font.body }}>
            This browser could not preview the PDF inline.
          </div>
          <a
            href={request.offer_document_url}
            target="_blank"
            rel="noreferrer"
            style={{
              font: theme.font.label,
              color: theme.color.accentText,
              textDecoration: "none",
            }}
          >
            Open PDF in a new tab
          </a>
        </div>
      </object>
    );
  }

  return (
    <div
      style={{
        minHeight: "420px",
        display: "grid",
        placeItems: "center",
        textAlign: "center",
        gap: "12px",
        color: theme.color.textMuted,
      }}
    >
      <DocumentIcon />
      <div style={{ font: theme.font.body }}>No offer document attached.</div>
    </div>
  );
}

function PanelMessage({ title, body, tone = "neutral" }) {
  const color = tone === "danger" ? theme.color.danger : theme.color.textMuted;

  return (
    <div
      style={{
        minHeight: "320px",
        display: "grid",
        placeItems: "center",
        padding: "32px",
        textAlign: "center",
      }}
    >
      <div style={{ display: "grid", gap: "8px", maxWidth: "420px" }}>
        <div style={{ font: theme.font.heading, color: theme.color.text }}>{title}</div>
        <div style={{ font: theme.font.body, color }}>{body}</div>
      </div>
    </div>
  );
}

function StatusPill({ status }) {
  const colors = getStatusColors(status);

  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        minHeight: "24px",
        padding: "0 10px",
        borderRadius: "999px",
        background: colors.background,
        color: colors.text,
        font: theme.font.label,
        whiteSpace: "nowrap",
      }}
    >
      {status}
    </span>
  );
}

function StatusDropdown({ currentStatus, disabled, onSelect }) {
  const [isOpen, setIsOpen] = useState(false);

  function handleToggle() {
    if (disabled) {
      return;
    }
    setIsOpen((current) => !current);
  }

  function handleSelect(nextStatus) {
    setIsOpen(false);
    onSelect(nextStatus);
  }

  return (
    <div style={{ position: "relative", flexShrink: 0 }}>
      <button
        type="button"
        onClick={handleToggle}
        disabled={disabled}
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: "8px",
          padding: "0",
          color: theme.color.text,
          cursor: disabled ? "not-allowed" : "pointer",
          opacity: disabled ? 0.7 : 1,
        }}
      >
        <StatusPill status={currentStatus} />
        <ChevronDownIcon />
      </button>

      {isOpen ? (
        <div
          style={{
            position: "absolute",
            top: "calc(100% + 8px)",
            right: 0,
            minWidth: "160px",
            padding: "6px",
            borderRadius: theme.radius.medium,
            border: `1px solid ${theme.color.border}`,
            background: theme.color.surface,
            boxShadow: theme.shadow.card,
            zIndex: 5,
          }}
        >
          {STATUS_FLOW.map((status) => (
            <button
              key={status}
              type="button"
              onClick={() => handleSelect(status)}
              disabled={status === currentStatus}
              style={{
                width: "100%",
                display: "flex",
                alignItems: "center",
                gap: "10px",
                padding: "10px 12px",
                borderRadius: theme.radius.small,
                color: status === currentStatus ? theme.color.textMuted : theme.color.text,
                background: status === currentStatus ? theme.color.surfaceMuted : "transparent",
                cursor: status === currentStatus ? "default" : "pointer",
              }}
            >
              <StatusDot status={status} />
              <span style={{ font: theme.font.body }}>{status}</span>
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function StatusDot({ status }) {
  const colors = getStatusColors(status);

  return (
    <span
      aria-hidden="true"
      style={{
        width: "8px",
        height: "8px",
        borderRadius: "999px",
        background: colors.text,
        flexShrink: 0,
      }}
    />
  );
}

function getStatusColors(status) {
  if (status === "Open") {
    return {
      background: theme.color.accentSoft,
      text: theme.color.accentText,
    };
  }

  if (status === "In Progress") {
    return {
      background: theme.color.warningSoft,
      text: theme.color.warning,
    };
  }

  return {
    background: theme.color.successSoft,
    text: theme.color.success,
  };
}

function buildTimelineSteps(statusHistory) {
  const statusByName = new Map(statusHistory.map((entry) => [entry.status, entry]));

  return STATUS_FLOW.map((status) => ({
    status,
    created_at: statusByName.get(status)?.created_at ?? null,
    completed: statusByName.has(status),
  }));
}

function formatMoney(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  return currencyFormatter.format(Number(value));
}

function formatDate(value) {
  if (!value) {
    return "—";
  }
  return dateFormatter.format(new Date(value));
}

function formatDateTime(value) {
  if (!value) {
    return "—";
  }
  return dateTimeFormatter.format(new Date(value));
}

function formatTimelineDateTime(value) {
  if (!value) {
    return "—";
  }

  const formatted = dateTimeFormatter.format(new Date(value));
  const parts = formatted.split(", ");
  if (parts.length >= 3) {
    return `${parts[0]}, ${parts[1]} — ${parts.slice(2).join(", ")}`;
  }
  return formatted;
}

function truncateStyle() {
  return {
    overflow: "hidden",
    whiteSpace: "nowrap",
    textOverflow: "ellipsis",
  };
}

function BackIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M15 6 9 12l6 6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ChevronDownIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="m6 9 6 6 6-6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function DocumentIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M8 3h6l5 5v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M14 3v5h5"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
