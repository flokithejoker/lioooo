from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from services.doc2order.commodity_groups import get_commodity_group_by_id
from services.requests.database import (
    connect_database,
    get_offer_document_path,
    init_database,
)
from services.requests.schemas import (
    SubmitRequestPayload,
    UpdateRequestStatusPayload,
    format_validation_error,
)


class RequestValidationError(ValueError):
    pass


class RequestNotFoundError(ValueError):
    pass


def submit_request(
    payload: dict[str, Any],
    *,
    offer_document: bytes | None = None,
) -> dict[str, object]:
    init_database()
    validated_payload = _validate_payload(payload)
    commodity = get_commodity_group_by_id(validated_payload.commodity_group_id)
    if commodity is None:
        raise RequestValidationError("commodity_group_id: unknown commodity group ID")

    timestamp = _utc_timestamp()

    try:
        with connect_database() as connection:
            request_id = _insert_request(connection, validated_payload, commodity, timestamp)
            _insert_order_lines(connection, request_id, validated_payload)
            _insert_status_history(connection, request_id, timestamp)
            _save_offer_document(request_id, offer_document)
    except sqlite3.DatabaseError as exc:
        raise RuntimeError(f"Failed to store request: {exc}") from exc

    return {
        "data": {
            "id": request_id,
            "current_status": "Open",
            "created_at": timestamp,
        }
    }


def list_requests() -> dict[str, object]:
    init_database()

    with connect_database() as connection:
        rows = connection.execute(
            """
            SELECT
              id,
              title,
              vendor_name,
              department,
              total_cost,
              total_cost_incl_vat,
              current_status,
              created_at
            FROM requests
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()

    return {
        "data": [_serialize_request_summary(row) for row in rows],
    }


def get_request_detail(request_id: int) -> dict[str, object]:
    init_database()

    with connect_database() as connection:
        request_row = connection.execute(
            "SELECT * FROM requests WHERE id = ?",
            (request_id,),
        ).fetchone()
        if request_row is None:
            raise RequestNotFoundError(f"Request {request_id} was not found.")

        order_line_rows = connection.execute(
            """
            SELECT
              line_index,
              description,
              unit_price,
              discount,
              amount,
              unit,
              total_price
            FROM request_order_lines
            WHERE request_id = ?
            ORDER BY line_index
            """,
            (request_id,),
        ).fetchall()
        status_rows = connection.execute(
            """
            SELECT
              status,
              created_at
            FROM request_status_history
            WHERE request_id = ?
            ORDER BY created_at
            """,
            (request_id,),
        ).fetchall()

    data = dict(request_row)
    data["order_lines"] = [dict(row) for row in order_line_rows]
    data["status_history"] = [dict(row) for row in status_rows]
    data["offer_document_url"] = _build_offer_document_url(request_id) if _has_offer_document(request_id) else None
    return {"data": data}


def update_request_status(request_id: int, payload: dict[str, Any]) -> dict[str, object]:
    init_database()

    try:
        validated_payload = UpdateRequestStatusPayload.model_validate(payload)
    except ValidationError as exc:
        raise RequestValidationError(format_validation_error(exc)) from exc

    timestamp = _utc_timestamp()

    try:
        with connect_database() as connection:
            request_row = connection.execute(
                "SELECT id FROM requests WHERE id = ?",
                (request_id,),
            ).fetchone()
            if request_row is None:
                raise RequestNotFoundError(f"Request {request_id} was not found.")

            connection.execute(
                """
                UPDATE requests
                SET current_status = ?, updated_at = ?
                WHERE id = ?
                """,
                (validated_payload.status, timestamp, request_id),
            )
            connection.execute(
                """
                INSERT INTO request_status_history (
                  request_id,
                  status,
                  created_at
                ) VALUES (?, ?, ?)
                """,
                (request_id, validated_payload.status, timestamp),
            )
    except RequestNotFoundError:
        raise
    except sqlite3.DatabaseError as exc:
        raise RuntimeError(f"Failed to update request status: {exc}") from exc

    return {
        "data": {
            "id": request_id,
            "current_status": validated_payload.status,
            "updated_at": timestamp,
        }
    }


def _validate_payload(payload: dict[str, Any]) -> SubmitRequestPayload:
    try:
        return SubmitRequestPayload.model_validate(payload)
    except ValidationError as exc:
        raise RequestValidationError(format_validation_error(exc)) from exc


def _insert_request(
    connection: sqlite3.Connection,
    payload: SubmitRequestPayload,
    commodity: dict[str, str],
    timestamp: str,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO requests (
          requestor_name,
          department,
          title,
          vendor_name,
          vendor_vat_id,
          commodity_group_id,
          commodity_category,
          commodity_group,
          total_cost,
          total_cost_incl_vat,
          terms,
          current_status,
          created_at,
          updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.requestor_name,
            payload.department,
            payload.title,
            payload.vendor_name,
            payload.vendor_vat_id,
            commodity["id"],
            commodity["category"],
            commodity["commodity_group"],
            payload.total_cost,
            payload.total_cost_incl_vat,
            payload.terms,
            "Open",
            timestamp,
            timestamp,
        ),
    )
    return int(cursor.lastrowid)


def _insert_order_lines(
    connection: sqlite3.Connection,
    request_id: int,
    payload: SubmitRequestPayload,
) -> None:
    for index, line in enumerate(payload.order_lines):
        connection.execute(
            """
            INSERT INTO request_order_lines (
              request_id,
              line_index,
              description,
              unit_price,
              discount,
              amount,
              unit,
              total_price
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                index,
                line.description,
                line.unit_price,
                line.discount,
                line.amount,
                line.unit,
                line.total_price,
            ),
        )


def _insert_status_history(
    connection: sqlite3.Connection,
    request_id: int,
    timestamp: str,
) -> None:
    connection.execute(
        """
        INSERT INTO request_status_history (
          request_id,
          status,
          created_at
        ) VALUES (?, ?, ?)
        """,
        (request_id, "Open", timestamp),
    )


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _serialize_request_summary(row: sqlite3.Row) -> dict[str, object]:
    return {
        "id": row["id"],
        "title": row["title"],
        "vendor_name": row["vendor_name"],
        "department": row["department"],
        "total_cost": row["total_cost"],
        "total_cost_incl_vat": row["total_cost_incl_vat"],
        "current_status": row["current_status"],
        "created_at": row["created_at"],
    }


def _save_offer_document(request_id: int, offer_document: bytes | None) -> None:
    if offer_document is None:
        return

    offer_document_path = get_offer_document_path(request_id)
    offer_document_path.parent.mkdir(parents=True, exist_ok=True)
    offer_document_path.write_bytes(offer_document)


def _has_offer_document(request_id: int) -> bool:
    return get_offer_document_path(request_id).is_file()


def _build_offer_document_url(request_id: int) -> str:
    return f"/api/requests/{request_id}/pdf"


def get_request_offer_document_path(request_id: int) -> Path:
    init_database()

    with connect_database() as connection:
        request_row = connection.execute(
            "SELECT id FROM requests WHERE id = ?",
            (request_id,),
        ).fetchone()
        if request_row is None:
            raise RequestNotFoundError(f"Request {request_id} was not found.")

    offer_document_path = get_offer_document_path(request_id)
    if not offer_document_path.is_file():
        raise RequestNotFoundError(f"Request {request_id} does not have an attached offer document.")
    return offer_document_path
