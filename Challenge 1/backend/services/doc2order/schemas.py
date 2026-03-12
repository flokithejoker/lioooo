from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ProcurementOrderLine(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(
        default=None,
        description="Offered item or service description only when explicit in the document.",
    )
    unit_price: float | None = Field(
        default=None,
        description=(
            "Numeric unit price excluding VAT. Prefer an explicit net unit price when stated. "
            "If only a gross unit price is stated, you may derive the excluding-VAT unit price only when the "
            "same position also provides explicit VAT information needed for the calculation."
        ),
    )
    discount: str | None = Field(
        default=None,
        description=(
            "Explicit line-item discount exactly as stated, for example 10%, -50 EUR, or Rabatt 5%. "
            "Do not calculate or normalize it."
        ),
    )
    amount: float | None = Field(
        default=None,
        description="Numeric quantity only when explicit in the document.",
    )
    unit: str | None = Field(
        default=None,
        description="Unit such as licenses, pcs, hours, or Stk. Only populate when explicit.",
    )
    total_price: float | None = Field(
        default=None,
        description=(
            "Numeric line total excluding VAT. Prefer an explicit net line total when stated. "
            "If only a gross line total is stated, you may derive the excluding-VAT line total only when the "
            "same position or summary charge also provides explicit VAT information needed for the calculation."
        ),
    )


class ProcurementRequestForm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requestor_name: str | None = Field(
        default=None,
        description=(
            "Full name of the requestor only when explicitly named in the document as recipient, requestor, "
            "or contact person for the request."
        ),
    )
    title: str | None = Field(
        default=None,
        description=(
            "Short request title. Prefer an explicit subject, offer title, or clear overall item or service "
            "label from the document. If the document does not provide one clearly, create a concise, suitable "
            "title that matches the offered product or service."
        ),
    )
    vendor_name: str | None = Field(
        default=None,
        description="Vendor name only when explicitly stated or clearly shown as the offer issuer.",
    )
    vendor_vat_id: str | None = Field(
        default=None,
        description=(
            "Vendor VAT ID only when explicitly present, including USt.-ID, VAT ID, UID, or equivalent."
        ),
    )
    order_lines: list[ProcurementOrderLine] = Field(
        default_factory=list,
        description=(
            "Ordered list of explicit offer line items with prices excluding VAT. Preserve document order. "
            "Use [] when no explicit lines can be extracted."
        ),
    )
    total_cost: float | None = Field(
        default=None,
        description=(
            "Overall total cost excluding VAT. Prefer an explicit overall net total when stated. "
            "If no explicit overall net total is stated, you may calculate it only from explicit net amounts, "
            "explicit net line totals, and explicit net summary charges such as shipping costs."
        ),
    )
    total_cost_incl_vat: float | None = Field(
        default=None,
        description=(
            "Overall total cost including VAT. Prefer an explicit overall gross total when stated. "
            "If no explicit overall gross total is stated, you may calculate it only from explicit net totals "
            "and explicit VAT amounts or from other explicit gross components."
        ),
    )
    terms: str | None = Field(
        default=None,
        description=(
            "Short summary of explicit terms and conditions from the document, such as payment terms, delivery "
            "terms, cancellation terms, or validity period. Summarize only what is explicitly stated."
        ),
    )
    department: str | None = Field(
        default=None,
        description="Requestor department only when explicitly stated in the document.",
    )


class OfferGuardrailCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_vendor_offer: bool = Field(
        description=(
            "True only when the document is clearly a vendor offer, quote, quotation, proposal, or Angebot."
        ),
    )
    reasoning: str = Field(
        description="Short explanation for why the document was classified as a vendor offer or not.",
    )


class CommodityGroupClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    commodity_group_id: str | None = Field(
        pattern=r"^\d{3}$",
        description=(
            "Return only the exact 3-digit commodity group ID from the provided list, for example 014. "
            "Do not include the commodity name, category, separators, or any extra text. "
            "Valid example: 014. Invalid example: 014 | Facility Management | Renovations. "
            "Return null when no provided commodity group fits."
        ),
    )
    reasoning: str = Field(
        description="Short explanation for why the selected commodity group fits the extracted request.",
    )
