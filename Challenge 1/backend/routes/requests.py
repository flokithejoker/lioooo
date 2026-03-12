from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from services.requests import (
    RequestNotFoundError,
    RequestValidationError,
    get_request_detail,
    get_request_offer_document_path,
    list_requests,
    submit_request,
    update_request_status,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/requests", tags=["requests"])


@router.post("", status_code=201)
async def create_request(
    request: Request,
    payload: str | None = Form(default=None),
    file: UploadFile | None = File(default=None),
) -> dict[str, object]:
    try:
        parsed_payload = await _parse_submit_payload(request, payload)
        offer_document = await _read_optional_offer_document(file)
        return submit_request(parsed_payload, offer_document=offer_document)
    except RequestValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Request submit failed")
        raise HTTPException(status_code=500, detail=f"Request submit failed: {exc}") from exc
    finally:
        if file is not None:
            try:
                await file.close()
            except Exception:
                pass


@router.get("")
def get_requests() -> dict[str, object]:
    try:
        return list_requests()
    except Exception as exc:
        logger.exception("Request list failed")
        raise HTTPException(status_code=500, detail=f"Request list failed: {exc}") from exc


@router.get("/{request_id}")
def get_request(request_id: int) -> dict[str, object]:
    try:
        return get_request_detail(request_id)
    except RequestNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Request detail failed")
        raise HTTPException(status_code=500, detail=f"Request detail failed: {exc}") from exc


@router.get("/{request_id}/pdf")
def get_request_pdf(request_id: int) -> FileResponse:
    try:
        offer_document_path = get_request_offer_document_path(request_id)
        return FileResponse(
            offer_document_path,
            media_type="application/pdf",
            headers={"Content-Disposition": "inline"},
        )
    except RequestNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Request PDF load failed")
        raise HTTPException(status_code=500, detail=f"Request PDF load failed: {exc}") from exc


@router.patch("/{request_id}/status")
def patch_request_status(request_id: int, payload: dict[str, Any]) -> dict[str, object]:
    try:
        return update_request_status(request_id, payload)
    except RequestValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RequestNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Request status update failed")
        raise HTTPException(status_code=500, detail=f"Request status update failed: {exc}") from exc


async def _parse_submit_payload(request: Request, payload: str | None) -> dict[str, Any]:
    content_type = request.headers.get("content-type", "")

    if content_type.startswith("multipart/form-data"):
        if payload is None or not payload.strip():
            raise HTTPException(status_code=400, detail="Missing form payload.")
        try:
            parsed_payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid JSON form payload.") from exc
        if not isinstance(parsed_payload, dict):
            raise HTTPException(status_code=400, detail="Submit payload must be a JSON object.")
        return parsed_payload

    parsed_payload = await request.json()
    if not isinstance(parsed_payload, dict):
        raise HTTPException(status_code=400, detail="Submit payload must be a JSON object.")
    return parsed_payload


async def _read_optional_offer_document(file: UploadFile | None) -> bytes | None:
    if file is None:
        return None

    filename = (file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Attached offer document must be a .pdf file.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Attached offer document is empty.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Attached offer document is not a valid PDF.")
    return content
