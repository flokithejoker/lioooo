from __future__ import annotations

import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from dotenv import load_dotenv
from fastapi import APIRouter, File, HTTPException, UploadFile

from services import run_extraction_pipeline
from services.doc2order.pipeline import OfferValidationError


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/doc2order", tags=["doc2order"])


def _env_float(name: str, default: float | None) -> float | None:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return float(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return int(raw)


@router.post("/extract")
async def extract_document(file: UploadFile = File(...)) -> dict[str, object]:
    try:
        max_pdf_size_mb = _env_int("DOC2ORDER_MAX_PDF_SIZE_MB", 15)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=f"Invalid environment configuration: {exc}") from exc

    filename = (file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a .pdf file.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF.")
    if len(content) > max_pdf_size_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"PDF too large (max {max_pdf_size_mb} MB).",
        )

    temp_pdf: Path | None = None
    try:
        with NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            temp_pdf = Path(tmp.name)

        return run_extraction_pipeline(
            input_pdf=temp_pdf,
            parser_provider=os.getenv("DOC2ORDER_PARSER_PROVIDER", "openai"),
            parser_model=os.getenv("DOC2ORDER_PARSER_MODEL", "gpt-5.2"),
            parser_api_key_env=os.getenv("DOC2ORDER_PARSER_API_KEY_ENV", "OPENAI_API_KEY") or None,
            parser_approach=os.getenv("DOC2ORDER_PARSER_APPROACH", "openai") or None,
            llm_provider=os.getenv("DOC2ORDER_LLM_PROVIDER", "openai"),
            llm_model=os.getenv("DOC2ORDER_LLM_MODEL", "gpt-5.2"),
            llm_api_key_env=os.getenv("DOC2ORDER_LLM_API_KEY_ENV", "OPENAI_API_KEY"),
            llm_temperature=_env_float("DOC2ORDER_LLM_TEMPERATURE", 0.1),
            llm_top_p=_env_float("DOC2ORDER_LLM_TOP_P", None),
            guardrail_llm_provider=os.getenv("DOC2ORDER_GUARDRAIL_LLM_PROVIDER", "openai"),
            guardrail_llm_model=os.getenv("DOC2ORDER_GUARDRAIL_LLM_MODEL", "gpt-4.1-mini"),
            guardrail_llm_api_key_env=os.getenv(
                "DOC2ORDER_GUARDRAIL_LLM_API_KEY_ENV",
                "OPENAI_API_KEY",
            ),
            commodity_llm_provider=os.getenv("DOC2ORDER_COMMODITY_LLM_PROVIDER", "openai"),
            commodity_llm_model=os.getenv("DOC2ORDER_COMMODITY_LLM_MODEL", "gpt-5.2"),
            commodity_llm_api_key_env=os.getenv(
                "DOC2ORDER_COMMODITY_LLM_API_KEY_ENV",
                "OPENAI_API_KEY",
            ),
            commodity_llm_temperature=_env_float("DOC2ORDER_COMMODITY_LLM_TEMPERATURE", 0.0),
        )
    except OfferValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Missing environment variable: {exc.args[0]}",
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Extraction pipeline failed")
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {exc}") from exc
    finally:
        try:
            file.file.close()
        except Exception:
            pass
        if temp_pdf is not None:
            temp_pdf.unlink(missing_ok=True)
