from __future__ import annotations

import math
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator


def _trim_text(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    return value


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("must be a string")
    trimmed = value.strip()
    return trimmed or None


def _required_text(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("must be a string")
    trimmed = value.strip()
    if not trimmed:
        raise ValueError("is required")
    return trimmed


VALID_REQUEST_STATUSES = ("Open", "In Progress", "Closed")


def _number(value: Any) -> float:
    if isinstance(value, bool):
        raise ValueError("must be a number")
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("is required")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("must be a valid number") from exc
    if not math.isfinite(number):
        raise ValueError("must be a finite number")
    return number


class SubmitOrderLine(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    unit_price: float
    discount: str | None = None
    amount: float
    unit: str
    total_price: float

    @field_validator("description", "unit", mode="before")
    @classmethod
    def trim_required_text(cls, value: Any) -> str:
        return _required_text(value)

    @field_validator("discount", mode="before")
    @classmethod
    def trim_optional_discount(cls, value: Any) -> str | None:
        return _optional_text(value)

    @field_validator("unit_price", "amount", "total_price", mode="before")
    @classmethod
    def parse_numeric_value(cls, value: Any) -> float:
        return _number(value)

    @field_validator("unit_price", "total_price")
    @classmethod
    def ensure_non_negative_price(cls, value: float) -> float:
        if value < 0:
            raise ValueError("must be greater than or equal to 0")
        return value

    @field_validator("amount")
    @classmethod
    def ensure_positive_amount(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("must be greater than 0")
        return value


class SubmitRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requestor_name: str
    department: str | None = None
    title: str
    vendor_name: str
    vendor_vat_id: str
    commodity_group_id: str
    commodity_category: str | None = None
    commodity_group: str | None = None
    total_cost: float
    total_cost_incl_vat: float
    terms: str
    order_lines: list[SubmitOrderLine]

    @field_validator(
        "requestor_name",
        "title",
        "vendor_name",
        "vendor_vat_id",
        "commodity_group_id",
        "terms",
        mode="before",
    )
    @classmethod
    def trim_required_fields(cls, value: Any) -> str:
        return _required_text(value)

    @field_validator("department", "commodity_category", "commodity_group", mode="before")
    @classmethod
    def trim_optional_fields(cls, value: Any) -> str | None:
        return _optional_text(value)

    @field_validator("total_cost", "total_cost_incl_vat", mode="before")
    @classmethod
    def parse_total_costs(cls, value: Any) -> float:
        return _number(value)

    @field_validator("total_cost", "total_cost_incl_vat")
    @classmethod
    def ensure_non_negative_totals(cls, value: float) -> float:
        if value < 0:
            raise ValueError("must be greater than or equal to 0")
        return value

    @field_validator("commodity_group_id")
    @classmethod
    def ensure_three_digit_commodity_id(cls, value: str) -> str:
        if len(value) != 3 or not value.isdigit():
            raise ValueError("must be a 3-digit commodity group ID")
        return value

    @field_validator("order_lines")
    @classmethod
    def ensure_order_lines_present(cls, value: list[SubmitOrderLine]) -> list[SubmitOrderLine]:
        if not value:
            raise ValueError("must contain at least one order line")
        return value

    @model_validator(mode="after")
    def validate_total_order(self) -> "SubmitRequestPayload":
        if self.total_cost_incl_vat < self.total_cost:
            raise ValueError("total_cost_incl_vat must be greater than or equal to total_cost")
        return self


class UpdateRequestStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str

    @field_validator("status", mode="before")
    @classmethod
    def trim_required_status(cls, value: Any) -> str:
        return _required_text(value)

    @field_validator("status")
    @classmethod
    def ensure_known_status(cls, value: str) -> str:
        if value not in VALID_REQUEST_STATUSES:
            raise ValueError(f"must be one of: {', '.join(VALID_REQUEST_STATUSES)}")
        return value


def format_validation_error(error: ValidationError) -> str:
    messages: list[str] = []
    for item in error.errors():
        path = ".".join(str(part) for part in item["loc"]) or "payload"
        messages.append(f"{path}: {item['msg']}")
    return " ".join(messages)
