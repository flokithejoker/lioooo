from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from main import app
import services.requests.service as service_module
from services.requests import get_database_path, init_database, submit_request


client = TestClient(app)


def _payload() -> dict[str, object]:
    return {
        "requestor_name": "Lukas Heinzmann",
        "department": "",
        "title": "Adobe Creative Cloud Subscription",
        "vendor_name": "Adobe",
        "vendor_vat_id": "DE123456789",
        "commodity_group_id": "031",
        "commodity_category": "Wrong Category",
        "commodity_group": "Wrong Group",
        "total_cost": "1000.00",
        "total_cost_incl_vat": "1190.00",
        "terms": "Payment due within 30 days.",
        "order_lines": [
            {
                "description": "Adobe Photoshop License",
                "unit_price": "200.00",
                "discount": "",
                "amount": "5",
                "unit": "licenses",
                "total_price": "1000.00",
            }
        ],
    }


def _read_rows(database_path: Path, query: str) -> list[sqlite3.Row]:
    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        return connection.execute(query).fetchall()


def _pdf_bytes() -> bytes:
    return b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def test_init_database_creates_tables_and_indexes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    init_database()

    tables = {
        row["name"]
        for row in _read_rows(
            database_path,
            "SELECT name FROM sqlite_master WHERE type = 'table'",
        )
    }
    indexes = {
        row["name"]
        for row in _read_rows(
            database_path,
            "SELECT name FROM sqlite_master WHERE type = 'index'",
        )
    }

    assert database_path == get_database_path()
    assert {"requests", "request_order_lines", "request_status_history"} <= tables
    assert "idx_requests_current_status" in indexes
    assert "idx_request_order_lines_request_id_line_index" in indexes
    assert "idx_request_status_history_request_id_created_at" in indexes


def test_submit_request_persists_request_lines_and_status_history(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    response = client.post("/api/requests", json=_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["data"]["id"] == 1
    assert body["data"]["current_status"] == "Open"
    assert body["data"]["created_at"].endswith("Z")

    request_rows = _read_rows(database_path, "SELECT * FROM requests")
    order_line_rows = _read_rows(database_path, "SELECT * FROM request_order_lines")
    status_rows = _read_rows(database_path, "SELECT * FROM request_status_history")

    assert len(request_rows) == 1
    assert len(order_line_rows) == 1
    assert len(status_rows) == 1
    assert request_rows[0]["department"] is None
    assert request_rows[0]["commodity_group_id"] == "031"
    assert request_rows[0]["commodity_category"] == "Information Technology"
    assert request_rows[0]["commodity_group"] == "Software"
    assert request_rows[0]["current_status"] == "Open"
    assert order_line_rows[0]["discount"] is None
    assert order_line_rows[0]["line_index"] == 0
    assert status_rows[0]["status"] == "Open"


def test_submit_request_rejects_invalid_payloads(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    missing_requestor = _payload()
    missing_requestor["requestor_name"] = "   "

    response = client.post("/api/requests", json=missing_requestor)

    assert response.status_code == 422
    assert "requestor_name" in response.json()["detail"]

    missing_order_line_value = _payload()
    missing_order_line_value["order_lines"] = [
        {
            "description": "",
            "unit_price": "200.00",
            "discount": "",
            "amount": "5",
            "unit": "licenses",
            "total_price": "1000.00",
        }
    ]

    response = client.post("/api/requests", json=missing_order_line_value)

    assert response.status_code == 422
    assert "order_lines.0.description" in response.json()["detail"]

    empty_order_lines = _payload()
    empty_order_lines["order_lines"] = []

    response = client.post("/api/requests", json=empty_order_lines)

    assert response.status_code == 422
    assert "order_lines" in response.json()["detail"]


def test_request_overview_endpoints_return_list_and_detail(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    client.post("/api/requests", json=_payload())

    list_response = client.get("/api/requests")

    assert list_response.status_code == 200
    list_body = list_response.json()
    assert len(list_body["data"]) == 1
    assert list_body["data"][0]["id"] == 1
    assert list_body["data"][0]["title"] == "Adobe Creative Cloud Subscription"
    assert list_body["data"][0]["vendor_name"] == "Adobe"
    assert list_body["data"][0]["current_status"] == "Open"

    detail_response = client.get("/api/requests/1")

    assert detail_response.status_code == 200
    detail_body = detail_response.json()
    assert detail_body["data"]["id"] == 1
    assert detail_body["data"]["commodity_category"] == "Information Technology"
    assert detail_body["data"]["commodity_group"] == "Software"
    assert detail_body["data"]["offer_document_url"] is None
    assert detail_body["data"]["order_lines"][0]["description"] == "Adobe Photoshop License"
    assert detail_body["data"]["status_history"][0]["status"] == "Open"


def test_submit_request_with_pdf_stores_file_and_exposes_pdf_endpoint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    offers_dir = tmp_path / "offers"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))
    monkeypatch.setenv("PROCUREMENT_OFFERS_DIR", str(offers_dir))

    response = client.post(
        "/api/requests",
        data={"payload": json.dumps(_payload())},
        files={"file": ("offer.pdf", _pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 201
    assert (offers_dir / "1.pdf").read_bytes() == _pdf_bytes()

    detail_response = client.get("/api/requests/1")
    assert detail_response.status_code == 200
    assert detail_response.json()["data"]["offer_document_url"] == "/api/requests/1/pdf"

    pdf_response = client.get("/api/requests/1/pdf")
    assert pdf_response.status_code == 200
    assert pdf_response.headers["content-type"].startswith("application/pdf")
    assert pdf_response.headers["content-disposition"] == "inline"
    assert pdf_response.content == _pdf_bytes()


def test_request_detail_returns_404_for_unknown_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    response = client.get("/api/requests/999")

    assert response.status_code == 404
    assert "Request 999 was not found." == response.json()["detail"]


def test_patch_request_status_updates_request_and_appends_history(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    client.post("/api/requests", json=_payload())

    response = client.patch("/api/requests/1/status", json={"status": "In Progress"})

    assert response.status_code == 200
    body = response.json()
    assert body["data"]["id"] == 1
    assert body["data"]["current_status"] == "In Progress"
    assert body["data"]["updated_at"].endswith("Z")

    request_rows = _read_rows(database_path, "SELECT current_status FROM requests")
    status_rows = _read_rows(
        database_path,
        "SELECT status FROM request_status_history ORDER BY id",
    )

    assert request_rows[0]["current_status"] == "In Progress"
    assert [row["status"] for row in status_rows] == ["Open", "In Progress"]


def test_patch_request_status_rejects_invalid_status_and_unknown_request(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    client.post("/api/requests", json=_payload())

    invalid_status_response = client.patch("/api/requests/1/status", json={"status": "Done"})

    assert invalid_status_response.status_code == 422
    assert "must be one of: Open, In Progress, Closed" in invalid_status_response.json()["detail"]

    not_found_response = client.patch("/api/requests/999/status", json={"status": "Closed"})

    assert not_found_response.status_code == 404
    assert not_found_response.json()["detail"] == "Request 999 was not found."


def test_submit_request_rejects_invalid_numeric_total_and_unknown_commodity(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    invalid_number = _payload()
    invalid_number["order_lines"] = [
        {
            "description": "Adobe Photoshop License",
            "unit_price": "abc",
            "discount": "",
            "amount": "5",
            "unit": "licenses",
            "total_price": "1000.00",
        }
    ]

    response = client.post("/api/requests", json=invalid_number)

    assert response.status_code == 422
    assert "order_lines.0.unit_price" in response.json()["detail"]

    invalid_totals = _payload()
    invalid_totals["total_cost"] = "2000"
    invalid_totals["total_cost_incl_vat"] = "1500"

    response = client.post("/api/requests", json=invalid_totals)

    assert response.status_code == 422
    assert "total_cost_incl_vat must be greater than or equal to total_cost" in response.json()["detail"]

    unknown_commodity = _payload()
    unknown_commodity["commodity_group_id"] = "999"

    response = client.post("/api/requests", json=unknown_commodity)

    assert response.status_code == 422
    assert "unknown commodity group ID" in response.json()["detail"]


def test_submit_request_rolls_back_when_order_line_insert_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "procurement.db"
    monkeypatch.setenv("PROCUREMENT_DATABASE_PATH", str(database_path))

    def fail_insert_order_lines(*args, **kwargs):
        raise sqlite3.IntegrityError("line insert failed")

    monkeypatch.setattr(service_module, "_insert_order_lines", fail_insert_order_lines)

    with pytest.raises(RuntimeError):
        submit_request(_payload())

    request_rows = _read_rows(database_path, "SELECT * FROM requests")
    assert request_rows == []
