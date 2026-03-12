from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

import routes.doc2order as doc2order_module
from main import app
from services.doc2order.pipeline import OfferValidationError
from services.doc2order.schemas import ProcurementOrderLine, ProcurementRequestForm


client = TestClient(app)


def _pdf_bytes() -> bytes:
    return b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def _response() -> dict[str, object]:
    form = ProcurementRequestForm(
        requestor_name="Lukas Heinzmann",
        title="MacBook Air",
        vendor_name="Apple",
        vendor_vat_id="DE258811348",
        order_lines=[
            ProcurementOrderLine(
                description='13" MacBook Air',
                unit_price=1467.61,
                discount=None,
                amount=1.0,
                unit=None,
                total_price=1467.61,
            )
        ],
        total_cost=1467.61,
        total_cost_incl_vat=1759.01,
        terms="Payment due within 30 days.",
        department=None,
    )
    data = form.model_dump(mode="json")
    data["commodity_group_id"] = "029"
    data["commodity_category"] = "Information Technology"
    data["commodity_group"] = "Hardware"
    return {
        "data": data,
        "meta": {
            "parser": "openai/gpt-5.2",
            "extraction_llm": "openai/gpt-5.2",
            "guardrail_llm": "openai/gpt-4.1-mini",
            "commodity_llm": "openai/gpt-5.2",
        },
        "warnings": [],
    }

def test_health_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_extract_rejects_non_pdf_extension() -> None:
    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.txt", _pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Please upload a .pdf file."


def test_extract_rejects_empty_upload() -> None:
    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.pdf", b"", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is empty."


def test_extract_rejects_invalid_pdf_header() -> None:
    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.pdf", b"not-a-pdf", "application/pdf")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is not a valid PDF."


def test_extract_rejects_oversized_pdf(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DOC2ORDER_MAX_PDF_SIZE_MB", "0")

    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.pdf", _pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "PDF too large (max 0 MB)."


def test_extract_maps_offer_validation_error_to_422(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run_pipeline(*_args, **_kwargs):
        raise OfferValidationError("Document is not a vendor offer.")

    monkeypatch.setattr(doc2order_module, "run_extraction_pipeline", fake_run_pipeline)

    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.pdf", _pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Document is not a vendor offer."


def test_extract_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doc2order_module, "run_extraction_pipeline", lambda *_args, **_kwargs: _response())

    response = client.post(
        "/api/doc2order/extract",
        files={"file": ("offer.pdf", _pdf_bytes(), "application/pdf")},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["meta"]["parser"] == "openai/gpt-5.2"
    assert body["data"]["vendor_name"] == "Apple"
    assert body["data"]["total_cost"] == 1467.61
    assert body["data"]["total_cost_incl_vat"] == 1759.01
    assert body["data"]["terms"] == "Payment due within 30 days."
    assert body["data"]["commodity_group_id"] == "029"
    assert body["data"]["commodity_category"] == "Information Technology"
    assert body["data"]["commodity_group"] == "Hardware"
