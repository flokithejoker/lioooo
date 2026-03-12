import { useRef, useState } from "react";

import { theme } from "../design";

const CARD_STYLE = {
  background: theme.color.surface,
  border: `1px solid ${theme.color.border}`,
  borderRadius: theme.radius.large,
  boxShadow: theme.shadow.card,
  padding: "24px",
};

const DETAIL_GRID_STYLE = {
  display: "grid",
  gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
  columnGap: "24px",
  rowGap: theme.space.field,
};

const FULL_WIDTH_STYLE = {
  gridColumn: "1 / -1",
};

const COMMODITY_GROUPS = {
  "General Services": [
    "Accommodation Rentals",
    "Membership Fees",
    "Workplace Safety",
    "Consulting",
    "Financial Services",
    "Fleet Management",
    "Recruitment Services",
    "Professional Development",
    "Miscellaneous Services",
    "Insurance",
  ],
  "Facility Management": [
    "Electrical Engineering",
    "Facility Management Services",
    "Security",
    "Renovations",
    "Office Equipment",
    "Energy Management",
    "Maintenance",
    "Cafeteria and Kitchenettes",
    "Cleaning",
  ],
  "Publishing Production": [
    "Audio and Visual Production",
    "Books/Videos/CDs",
    "Printing Costs",
    "Software Development for Publishing",
    "Material Costs",
    "Shipping for Production",
    "Digital Product Development",
    "Pre-production",
    "Post-production Costs",
  ],
  "Information Technology": ["Hardware", "IT Services", "Software"],
  Logistics: [
    "Courier, Express, and Postal Services",
    "Warehousing and Material Handling",
    "Transportation Logistics",
    "Delivery Services",
  ],
  "Marketing & Advertising": [
    "Advertising",
    "Outdoor Advertising",
    "Marketing Agencies",
    "Direct Mail",
    "Customer Communication",
    "Online Marketing",
    "Events",
    "Promotional Materials",
  ],
  Production: [
    "Warehouse and Operational Equipment",
    "Production Machinery",
    "Spare Parts",
    "Internal Transportation",
    "Production Materials",
    "Consumables",
    "Maintenance and Repairs",
  ],
};

const COMMODITY_CATEGORIES = Object.keys(COMMODITY_GROUPS);
const COMMODITY_ID_BY_GROUP = Object.fromEntries(
  [
    ["001", "Accommodation Rentals"],
    ["002", "Membership Fees"],
    ["003", "Workplace Safety"],
    ["004", "Consulting"],
    ["005", "Financial Services"],
    ["006", "Fleet Management"],
    ["007", "Recruitment Services"],
    ["008", "Professional Development"],
    ["009", "Miscellaneous Services"],
    ["010", "Insurance"],
    ["011", "Electrical Engineering"],
    ["012", "Facility Management Services"],
    ["013", "Security"],
    ["014", "Renovations"],
    ["015", "Office Equipment"],
    ["016", "Energy Management"],
    ["017", "Maintenance"],
    ["018", "Cafeteria and Kitchenettes"],
    ["019", "Cleaning"],
    ["020", "Audio and Visual Production"],
    ["021", "Books/Videos/CDs"],
    ["022", "Printing Costs"],
    ["023", "Software Development for Publishing"],
    ["024", "Material Costs"],
    ["025", "Shipping for Production"],
    ["026", "Digital Product Development"],
    ["027", "Pre-production"],
    ["028", "Post-production Costs"],
    ["029", "Hardware"],
    ["030", "IT Services"],
    ["031", "Software"],
    ["032", "Courier, Express, and Postal Services"],
    ["033", "Warehousing and Material Handling"],
    ["034", "Transportation Logistics"],
    ["035", "Delivery Services"],
    ["036", "Advertising"],
    ["037", "Outdoor Advertising"],
    ["038", "Marketing Agencies"],
    ["039", "Direct Mail"],
    ["040", "Customer Communication"],
    ["041", "Online Marketing"],
    ["042", "Events"],
    ["043", "Promotional Materials"],
    ["044", "Warehouse and Operational Equipment"],
    ["045", "Production Machinery"],
    ["046", "Spare Parts"],
    ["047", "Internal Transportation"],
    ["048", "Production Materials"],
    ["049", "Consumables"],
    ["050", "Maintenance and Repairs"],
  ].map(([id, group]) => [group, id]),
);

function createEmptyLine() {
  return {
    description: "",
    unit_price: "",
    discount: "",
    amount: "",
    unit: "",
    total_price: "",
  };
}

function createEmptyForm() {
  return {
    requestor_name: "",
    title: "",
    vendor_name: "",
    vendor_vat_id: "",
    commodity_group_id: "",
    commodity_category: "",
    commodity_group: "",
    total_cost: "",
    total_cost_incl_vat: "",
    terms: "",
    department: "",
    order_lines: [createEmptyLine()],
  };
}

function trimText(value) {
  return typeof value === "string" ? value.trim() : "";
}

function parseNumber(value) {
  const trimmed = trimText(value);
  if (!trimmed) {
    return null;
  }

  const parsed = Number(trimmed);
  return Number.isFinite(parsed) ? parsed : null;
}

function validateForm(form) {
  const errors = {};

  if (!trimText(form.requestor_name)) {
    errors.requestor_name = "Requestor name is required.";
  }
  if (!trimText(form.title)) {
    errors.title = "Title is required.";
  }
  if (!trimText(form.vendor_name)) {
    errors.vendor_name = "Vendor name is required.";
  }
  if (!trimText(form.vendor_vat_id)) {
    errors.vendor_vat_id = "Vendor VAT ID is required.";
  }
  if (!trimText(form.commodity_group_id) || !trimText(form.commodity_category) || !trimText(form.commodity_group)) {
    errors.commodity_group_id = "Choose a commodity category and group.";
  }
  if (!trimText(form.terms)) {
    errors.terms = "Terms are required.";
  }

  const totalCost = parseNumber(form.total_cost);
  if (totalCost === null || totalCost < 0) {
    errors.total_cost = "Enter a valid total cost excluding VAT.";
  }

  const totalCostInclVat = parseNumber(form.total_cost_incl_vat);
  if (totalCostInclVat === null || totalCostInclVat < 0) {
    errors.total_cost_incl_vat = "Enter a valid total cost including VAT.";
  }

  if (
    totalCost !== null &&
    totalCostInclVat !== null &&
    totalCostInclVat < totalCost
  ) {
    errors.total_cost_incl_vat = "Total cost incl. VAT must be greater than or equal to excl. VAT.";
  }

  if (!Array.isArray(form.order_lines) || form.order_lines.length === 0) {
    errors.order_lines = "Add at least one order line.";
    return errors;
  }

  form.order_lines.forEach((line, index) => {
    if (!trimText(line.description)) {
      errors[`order_lines.${index}.description`] = "Description is required.";
    }

    const unitPrice = parseNumber(line.unit_price);
    if (unitPrice === null || unitPrice < 0) {
      errors[`order_lines.${index}.unit_price`] = "Enter a valid unit price.";
    }

    const amount = parseNumber(line.amount);
    if (amount === null || amount <= 0) {
      errors[`order_lines.${index}.amount`] = "Enter an amount greater than 0.";
    }

    if (!trimText(line.unit)) {
      errors[`order_lines.${index}.unit`] = "Unit is required.";
    }

    const totalPrice = parseNumber(line.total_price);
    if (totalPrice === null || totalPrice < 0) {
      errors[`order_lines.${index}.total_price`] = "Enter a valid total price.";
    }
  });

  return errors;
}

export function NewRequestPage() {
  const [form, setForm] = useState(createEmptyForm);
  const [fieldErrors, setFieldErrors] = useState({});
  const [warnings, setWarnings] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadNotice, setUploadNotice] = useState("");
  const [formNotice, setFormNotice] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [error, setError] = useState("");
  const fileInputRef = useRef(null);

  function clearFieldError(path) {
    setFieldErrors((current) => {
      if (!current[path]) {
        return current;
      }
      const next = { ...current };
      delete next[path];
      return next;
    });
  }

  function updateField(field, value) {
    clearFieldError(field);
    setFormNotice("");
    setSubmitError("");
    setForm((current) => ({ ...current, [field]: value }));
  }

  function updateLine(index, field, value) {
    clearFieldError(`order_lines.${index}.${field}`);
    clearFieldError("order_lines");
    setFormNotice("");
    setSubmitError("");
    setForm((current) => ({
      ...current,
      order_lines: current.order_lines.map((line, lineIndex) =>
        lineIndex === index ? { ...line, [field]: value } : line,
      ),
    }));
  }

  function addLine() {
    clearFieldError("order_lines");
    setFormNotice("");
    setForm((current) => ({
      ...current,
      order_lines: [...current.order_lines, createEmptyLine()],
    }));
  }

  function removeLine(index) {
    setFormNotice("");
    setFieldErrors((current) => {
      const next = {};
      Object.entries(current).forEach(([key, value]) => {
        if (!key.startsWith("order_lines.")) {
          next[key] = value;
          return;
        }

        const match = key.match(/^order_lines\.(\d+)\.(.+)$/);
        if (!match) {
          next[key] = value;
          return;
        }

        const lineIndex = Number(match[1]);
        const field = match[2];

        if (lineIndex === index) {
          return;
        }

        const adjustedIndex = lineIndex > index ? lineIndex - 1 : lineIndex;
        next[`order_lines.${adjustedIndex}.${field}`] = value;
      });
      return next;
    });
    setForm((current) => ({
      ...current,
      order_lines:
        current.order_lines.length === 1
          ? [createEmptyLine()]
          : current.order_lines.filter((_, lineIndex) => lineIndex !== index),
    }));
  }

  function resetForm() {
    setForm(createEmptyForm());
    setFieldErrors({});
    setFormNotice("");
    setSubmitError("");
    clearSelectedFile();
  }

  function clearSelectedFile() {
    setSelectedFile(null);
    setWarnings([]);
    setUploadNotice("");
    setError("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  function handleFileChange(event) {
    const file = event.target.files?.[0] ?? null;
    setSelectedFile(file);
    setFormNotice("");
    setWarnings([]);
    setUploadNotice("");
    setError("");
  }

  function handleCommodityCategoryChange(category) {
    clearFieldError("commodity_group_id");
    setFormNotice("");
    setSubmitError("");
    setForm((current) => ({
      ...current,
      commodity_category: category,
      commodity_group: (COMMODITY_GROUPS[category] ?? []).includes(current.commodity_group)
        ? current.commodity_group
        : "",
      commodity_group_id: (COMMODITY_GROUPS[category] ?? []).includes(current.commodity_group)
        ? current.commodity_group_id
        : "",
    }));
  }

  function handleCommodityGroupChange(group) {
    clearFieldError("commodity_group_id");
    setFormNotice("");
    setSubmitError("");
    setForm((current) => ({
      ...current,
      commodity_group: group,
      commodity_group_id: COMMODITY_ID_BY_GROUP[group] ?? "",
    }));
  }

  async function handleExtract() {
    if (!selectedFile) {
      setError("Choose a vendor offer PDF first.");
      setUploadNotice("");
      return;
    }

    const payload = new FormData();
    payload.append("file", selectedFile);

    setIsExtracting(true);
    setError("");
    setUploadNotice("");
    setSubmitError("");

    try {
      const response = await fetch("/api/doc2order/extract", {
        method: "POST",
        body: payload,
      });

      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.detail || "Extraction failed.");
      }

      setForm({
        requestor_name: body.data.requestor_name ?? "",
        title: body.data.title ?? "",
        vendor_name: body.data.vendor_name ?? "",
        vendor_vat_id: body.data.vendor_vat_id ?? "",
        commodity_group_id: body.data.commodity_group_id ?? "",
        commodity_category: body.data.commodity_category ?? "",
        commodity_group: body.data.commodity_group ?? "",
        total_cost:
          body.data.total_cost === null || body.data.total_cost === undefined
            ? ""
            : String(body.data.total_cost),
        total_cost_incl_vat:
          body.data.total_cost_incl_vat === null || body.data.total_cost_incl_vat === undefined
            ? ""
            : String(body.data.total_cost_incl_vat),
        terms: body.data.terms ?? "",
        department: body.data.department ?? "",
        order_lines:
          body.data.order_lines?.length > 0
            ? body.data.order_lines.map((line) => ({
                description: line.description ?? "",
                unit_price:
                  line.unit_price === null || line.unit_price === undefined
                    ? ""
                    : String(line.unit_price),
                discount: line.discount ?? "",
                amount:
                  line.amount === null || line.amount === undefined
                    ? ""
                    : String(line.amount),
                unit: line.unit ?? "",
                total_price:
                  line.total_price === null || line.total_price === undefined
                    ? ""
                    : String(line.total_price),
              }))
            : [createEmptyLine()],
      });
      setFieldErrors({});
      setWarnings(body.warnings ?? []);
      setUploadNotice("Extracted");
    } catch (extractError) {
      setError(extractError instanceof Error ? extractError.message : "Extraction failed.");
      setWarnings([]);
    } finally {
      setIsExtracting(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormNotice("");
    setSubmitError("");

    const nextFieldErrors = validateForm(form);
    setFieldErrors(nextFieldErrors);
    if (Object.keys(nextFieldErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);

    try {
      const payload = new FormData();
      payload.append("payload", JSON.stringify(form));
      if (selectedFile) {
        payload.append("file", selectedFile);
      }

      const response = await fetch("/api/requests", {
        method: "POST",
        body: payload,
      });

      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.detail || "Request submission failed.");
      }

      setForm(createEmptyForm());
      setFieldErrors({});
      clearSelectedFile();
      setFormNotice(`Request submitted as #${body.data.id}.`);
    } catch (submitRequestError) {
      setSubmitError(
        submitRequestError instanceof Error
          ? submitRequestError.message
          : "Request submission failed.",
      );
    } finally {
      setIsSubmitting(false);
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
            Submit Request
          </div>
          <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
            Upload a vendor offer, review the extracted fields, and finish the request manually.
          </div>
        </div>
      </header>

      <div
        className="page-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr)",
          gap: theme.space.section,
        }}
      >
        <section style={CARD_STYLE}>
          <div style={{ display: "grid", gap: theme.space.field }}>
            <div>
              <div style={{ font: theme.font.heading, marginBottom: "6px" }}>
                Vendor Offer
              </div>
              <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
                Optional shortcut. Upload a PDF offer to prefill the request form.
              </div>
            </div>

            <input
              id="vendor-offer-upload"
              ref={fileInputRef}
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleFileChange}
              style={{ display: "none" }}
            />

            {selectedFile ? (
              <div
                style={{
                  minHeight: "48px",
                  border: `1px solid ${theme.color.border}`,
                  borderRadius: theme.radius.medium,
                  background: theme.color.surface,
                  padding: "8px 12px",
                  display: "flex",
                  alignItems: "center",
                  gap: "12px",
                  flexWrap: "wrap",
                }}
              >
                <UploadChipIcon icon={<PdfIcon />} />
                <div
                  style={{
                    flex: "1 1 220px",
                    minWidth: 0,
                    font: theme.font.body,
                    color: theme.color.text,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                  }}
                >
                  {selectedFile.name}
                </div>
                <button
                  type="button"
                  onClick={clearSelectedFile}
                  aria-label="Clear selected file"
                  style={chipIconButtonStyle()}
                >
                  <CloseIcon />
                </button>
                <button
                  type="button"
                  onClick={handleExtract}
                  disabled={isExtracting}
                  style={primaryActionStyle()}
                >
                  {isExtracting ? "Extracting..." : "Extract"}
                </button>
              </div>
            ) : (
              <label
                htmlFor="vendor-offer-upload"
                style={{
                  minHeight: "48px",
                  border: `1px solid ${theme.color.border}`,
                  borderRadius: theme.radius.medium,
                  background: theme.color.surface,
                  padding: "0 14px",
                  display: "flex",
                  alignItems: "center",
                  gap: "12px",
                  cursor: "pointer",
                }}
              >
                <UploadChipIcon icon={<UploadIcon />} />
                <div
                  style={{
                    flex: 1,
                    minWidth: 0,
                    font: theme.font.body,
                    color: theme.color.textMuted,
                  }}
                >
                  Upload vendor offer (PDF)
                </div>
                <span
                  style={{
                    font: theme.font.label,
                    color: theme.color.accent,
                    flexShrink: 0,
                  }}
                >
                  Browse
                </span>
              </label>
            )}

            <InlineUploadFeedback notice={uploadNotice} error={error} warnings={warnings} />
          </div>
        </section>

        <form onSubmit={handleSubmit} style={{ display: "grid", gap: theme.space.section }}>
          <section style={CARD_STYLE}>
            <div style={{ display: "grid", gap: theme.space.field }}>
              <div>
                <div style={{ font: theme.font.heading, marginBottom: "6px" }}>
                  Request Details
                </div>
                <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
                  Fill the remaining values manually and review extracted data before submission.
                </div>
              </div>

              <div className="detail-grid" style={DETAIL_GRID_STYLE}>
                <Field
                  label="Requestor Name"
                  value={form.requestor_name}
                  onChange={(value) => updateField("requestor_name", value)}
                  error={fieldErrors.requestor_name}
                />
                <Field
                  label="Department (optional)"
                  value={form.department}
                  onChange={(value) => updateField("department", value)}
                />
                <div style={FULL_WIDTH_STYLE}>
                  <Field
                    label="Title / Short Description"
                    value={form.title}
                    onChange={(value) => updateField("title", value)}
                    error={fieldErrors.title}
                  />
                </div>
                <Field
                  label="Vendor Name"
                  value={form.vendor_name}
                  onChange={(value) => updateField("vendor_name", value)}
                  error={fieldErrors.vendor_name}
                />
                <Field
                  label="Vendor VAT ID"
                  value={form.vendor_vat_id}
                  onChange={(value) => updateField("vendor_vat_id", value)}
                  error={fieldErrors.vendor_vat_id}
                />
                <div style={FULL_WIDTH_STYLE}>
                  <CommodityGroupField
                    category={form.commodity_category}
                    commodityGroup={form.commodity_group}
                    onCategoryChange={handleCommodityCategoryChange}
                    onCommodityGroupChange={handleCommodityGroupChange}
                    error={fieldErrors.commodity_group_id}
                  />
                </div>
                <div style={FULL_WIDTH_STYLE}>
                  <TextareaField
                    label="Terms"
                    value={form.terms}
                    onChange={(value) => updateField("terms", value)}
                    error={fieldErrors.terms}
                  />
                </div>
              </div>
            </div>
          </section>

          <section style={CARD_STYLE}>
            <div style={{ display: "grid", gap: theme.space.field }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  gap: "16px",
                  alignItems: "center",
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <div style={{ font: theme.font.heading, marginBottom: "6px" }}>
                    Order Lines
                  </div>
                  <div style={{ font: theme.font.body, color: theme.color.textMuted }}>
                    Add, review, or correct the offered positions (excl. VAT).
                  </div>
                </div>
                <OutlineButton onClick={addLine} label="Add Line" />
              </div>

              <div style={{ display: "grid", gap: "12px" }}>
                {fieldErrors.order_lines ? (
                  <ErrorText>{fieldErrors.order_lines}</ErrorText>
                ) : null}
                <div
                  className="order-line-head"
                  style={{
                    display: "grid",
                    gridTemplateColumns: "2fr repeat(5, minmax(0, 1fr)) auto",
                    gap: "12px",
                    padding: "0 4px",
                    color: theme.color.textMuted,
                    font: theme.font.label,
                  }}
                >
                  <span>Description</span>
                  <span>Unit Price</span>
                  <span>Discount</span>
                  <span>Amount</span>
                  <span>Unit</span>
                  <span>Total Price</span>
                  <span />
                </div>

                {form.order_lines.map((line, index) => (
                  <div
                    key={`line-${index}`}
                    className="order-line-row"
                    style={{
                      display: "grid",
                      gridTemplateColumns: "2fr repeat(5, minmax(0, 1fr)) auto",
                      gap: "12px",
                      alignItems: "start",
                      padding: "6px 0",
                    }}
                  >
                    <FieldCompact
                      label="Description"
                      value={line.description}
                      onChange={(value) => updateLine(index, "description", value)}
                      error={fieldErrors[`order_lines.${index}.description`]}
                    />
                    <FieldCompact
                      label="Unit Price"
                      value={line.unit_price}
                      onChange={(value) => updateLine(index, "unit_price", value)}
                      error={fieldErrors[`order_lines.${index}.unit_price`]}
                      type="number"
                      step="any"
                      inputMode="decimal"
                    />
                    <FieldCompact
                      label="Discount"
                      value={line.discount}
                      onChange={(value) => updateLine(index, "discount", value)}
                    />
                    <FieldCompact
                      label="Amount"
                      value={line.amount}
                      onChange={(value) => updateLine(index, "amount", value)}
                      error={fieldErrors[`order_lines.${index}.amount`]}
                      type="number"
                      step="any"
                      inputMode="decimal"
                    />
                    <FieldCompact
                      label="Unit"
                      value={line.unit}
                      onChange={(value) => updateLine(index, "unit", value)}
                      error={fieldErrors[`order_lines.${index}.unit`]}
                    />
                    <FieldCompact
                      label="Total Price"
                      value={line.total_price}
                      onChange={(value) => updateLine(index, "total_price", value)}
                      error={fieldErrors[`order_lines.${index}.total_price`]}
                      type="number"
                      step="any"
                      inputMode="decimal"
                    />
                    <button
                      type="button"
                      onClick={() => removeLine(index)}
                      style={{
                        marginTop: "2px",
                        width: "38px",
                        height: "38px",
                        borderRadius: "12px",
                        background: theme.color.surfaceElevated,
                        color: theme.color.textMuted,
                      }}
                      aria-label={`Remove line ${index + 1}`}
                    >
                      <TrashIcon />
                    </button>
                  </div>
                ))}

                <div
                  className="stack-two-fields"
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
                    gap: "16px",
                    paddingTop: "8px",
                    borderTop: `1px solid ${theme.color.border}`,
                  }}
                >
                  <Field
                    label="Total Cost (excl. VAT)"
                    value={form.total_cost}
                    onChange={(value) => updateField("total_cost", value)}
                    error={fieldErrors.total_cost}
                    type="number"
                    step="any"
                    inputMode="decimal"
                  />
                  <Field
                    label="Total Cost (incl. VAT)"
                    value={form.total_cost_incl_vat}
                    onChange={(value) => updateField("total_cost_incl_vat", value)}
                    error={fieldErrors.total_cost_incl_vat}
                    type="number"
                    step="any"
                    inputMode="decimal"
                  />
                </div>
              </div>
            </div>
          </section>

          <div style={{ display: "flex", gap: "12px", flexWrap: "wrap" }}>
            <PrimaryButton
              type="submit"
              disabled={isSubmitting}
              label={isSubmitting ? "Submitting..." : "Submit Request"}
            />
            <GhostButton onClick={resetForm} label="Cancel" />
          </div>
          {formNotice ? (
            <div style={{ font: theme.font.body, color: theme.color.success }}>
              {formNotice}
            </div>
          ) : null}
          {submitError ? (
            <div style={{ font: theme.font.body, color: theme.color.danger }}>{submitError}</div>
          ) : null}
        </form>
      </div>
    </>
  );
}

function UploadChipIcon({ icon }) {
  return (
    <div
      style={{
        width: "32px",
        height: "32px",
        borderRadius: "10px",
        background: theme.color.surfaceElevated,
        display: "grid",
        placeItems: "center",
        color: theme.color.textMuted,
        flexShrink: 0,
      }}
    >
      {icon}
    </div>
  );
}

function inputStyle(error) {
  if (!error) {
    return undefined;
  }

  return {
    borderColor: theme.color.danger,
    boxShadow: "0 0 0 3px rgba(185, 28, 28, 0.12)",
  };
}

function ErrorText({ children }) {
  return <div style={{ font: theme.font.label, color: theme.color.danger }}>{children}</div>;
}

function Field({ label, value, onChange, error = "", type = "text", step, inputMode }) {
  return (
    <label style={{ display: "grid", gap: "6px" }}>
      <span style={{ font: theme.font.label, color: theme.color.textMuted }}>{label}</span>
      <input
        type={type}
        step={step}
        inputMode={inputMode}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={Boolean(error)}
        style={inputStyle(error)}
      />
      {error ? <ErrorText>{error}</ErrorText> : null}
    </label>
  );
}

function TextareaField({ label, value, onChange, error = "" }) {
  return (
    <label style={{ display: "grid", gap: "6px" }}>
      <span style={{ font: theme.font.label, color: theme.color.textMuted }}>{label}</span>
      <textarea
        rows={4}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={Boolean(error)}
        style={{ ...inputStyle(error), resize: "vertical", minHeight: "96px" }}
      />
      {error ? <ErrorText>{error}</ErrorText> : null}
    </label>
  );
}

function CommodityGroupField({
  category,
  commodityGroup,
  onCategoryChange,
  onCommodityGroupChange,
  error = "",
}) {
  const availableGroups = category ? COMMODITY_GROUPS[category] : [];

  return (
    <div style={{ display: "grid", gap: "6px" }}>
      <span style={{ font: theme.font.label, color: theme.color.textMuted }}>
        Commodity Group
      </span>
      <div
        className="stack-two-fields"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
          gap: "16px",
        }}
      >
        <label style={{ display: "grid", gap: "6px" }}>
          <span style={{ font: theme.font.label, color: theme.color.textMuted }}>
            Category
          </span>
          <select
            value={category}
            onChange={(event) => onCategoryChange(event.target.value)}
            aria-invalid={Boolean(error)}
            style={inputStyle(error)}
          >
            <option value="">Select category</option>
            {COMMODITY_CATEGORIES.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>

        <label style={{ display: "grid", gap: "6px" }}>
          <span style={{ font: theme.font.label, color: theme.color.textMuted }}>
            Group
          </span>
          <select
            value={commodityGroup}
            onChange={(event) => onCommodityGroupChange(event.target.value)}
            disabled={!category}
            aria-invalid={Boolean(error)}
            style={inputStyle(error)}
          >
            <option value="">{category ? "Select commodity group" : "Choose category first"}</option>
            {availableGroups.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      </div>
      {error ? <ErrorText>{error}</ErrorText> : null}
    </div>
  );
}

function FieldCompact({
  label,
  value,
  onChange,
  error = "",
  type = "text",
  step,
  inputMode,
}) {
  return (
    <label style={{ display: "grid", gap: "6px" }}>
      <span
        className="mobile-field-label"
        style={{
          font: theme.font.label,
          color: theme.color.textMuted,
          display: "none",
        }}
      >
        {label}
      </span>
      <input
        type={type}
        step={step}
        inputMode={inputMode}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={Boolean(error)}
        style={inputStyle(error)}
      />
      {error ? <ErrorText>{error}</ErrorText> : null}
    </label>
  );
}

function InlineUploadFeedback({ notice, error, warnings }) {
  const warningLabels = summarizeWarnings(warnings);

  if (!notice && !error && warningLabels.length === 0) {
    return null;
  }

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "10px",
        flexWrap: "wrap",
        minHeight: "20px",
        font: theme.font.body,
      }}
    >
      {error ? (
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            color: theme.color.danger,
          }}
        >
          <WarningIcon />
          {error}
        </span>
      ) : null}

      {!error && notice ? (
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            color: theme.color.success,
          }}
        >
          <CheckIcon />
          {notice}
        </span>
      ) : null}

      {!error && warningLabels.length > 0 ? (
        <span style={{ color: theme.color.warning }}>
          Review: {warningLabels.join(", ")}
        </span>
      ) : null}
    </div>
  );
}

function summarizeWarnings(warnings) {
  const mappedWarnings = warnings
    .map((warning) => {
      if (warning.includes("Commodity")) {
        return "commodity group";
      }
      if (warning.includes("title")) {
        return "title";
      }
      if (warning.includes("department")) {
        return "department";
      }
      if (warning.includes("requestor")) {
        return "requestor name";
      }
      if (warning.includes("VAT")) {
        return "vendor VAT ID";
      }
      if (warning.includes("order lines")) {
        return "order lines";
      }
      if (warning.includes("excluding VAT")) {
        return "total cost excl. VAT";
      }
      if (warning.includes("including VAT")) {
        return "total cost incl. VAT";
      }
      if (warning.includes("total cost")) {
        return "total cost";
      }
      return warning.replace(/\.$/, "");
    })
    .filter(Boolean);

  return [...new Set(mappedWarnings)];
}

function PrimaryButton({ label, ...props }) {
  return (
    <button {...props} style={primaryActionStyle()}>
      {label}
    </button>
  );
}

function OutlineButton({ label, ...props }) {
  return (
    <button
      type="button"
      {...props}
      style={{
        padding: "11px 16px",
        borderRadius: theme.radius.small,
        border: `1px solid ${theme.color.border}`,
        background: theme.color.surface,
        color: theme.color.text,
      }}
    >
      {label}
    </button>
  );
}

function GhostButton({ label, ...props }) {
  return (
    <button
      type="button"
      {...props}
      style={{
        padding: "11px 16px",
        borderRadius: theme.radius.small,
        background: theme.color.surfaceElevated,
        color: theme.color.text,
      }}
    >
      {label}
    </button>
  );
}

function primaryActionStyle() {
  return {
    padding: "10px 14px",
    borderRadius: theme.radius.small,
    background: theme.color.accent,
    color: "#ffffff",
    boxShadow: theme.shadow.subtle,
  };
}

function chipIconButtonStyle() {
  return {
    width: "28px",
    height: "28px",
    borderRadius: "999px",
    display: "grid",
    placeItems: "center",
    color: theme.color.textMuted,
    background: "transparent",
    flexShrink: 0,
  };
}

function UploadIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 16V6M8.5 9.5L12 6l3.5 3.5M5 18h14"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function PdfIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M8 3h6l5 5v11a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M14 3v5h5M9 15h6M9 18h4"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M6 6l12 12M18 6L6 18"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M5 12.5l4.2 4.2L19 7"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function WarningIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 8v5M12 17h.01M10.29 3.86 1.82 18a2 2 0 0 0 1.72 3h16.92A2 2 0 0 0 22.18 18L13.71 3.86a2 2 0 0 0-3.42 0Z"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M4 7h16M10 11v6M14 11v6M6 7l1 12h10l1-12M9 7V4h6v3"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
