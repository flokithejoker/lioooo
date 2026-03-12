from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from services.doc2order.commodity_groups import get_commodity_group_by_id
from services.doc2order.llm import LLM
from services.doc2order.parser import Parser
from services.doc2order.prompts import (
    COMMODITY_CLASSIFIER_SYSTEM_PROMPT,
    EXTRACTION_SYSTEM_PROMPT,
    GUARDRAIL_SYSTEM_PROMPT,
    build_commodity_classification_prompt,
)
from services.doc2order.schemas import (
    CommodityGroupClassification,
    OfferGuardrailCheck,
    ProcurementRequestForm,
)


class OfferValidationError(ValueError):
    pass


def run_extraction_pipeline(
    input_pdf: str | Path,
    *,
    parser_provider: str = "openai",
    parser_model: str = "gpt-5.2",
    parser_api_key_env: str | None = "OPENAI_API_KEY",
    parser_client: Any | None = None,
    parser_approach: str | None = None,
    llm_provider: str = "openai",
    llm_model: str = "gpt-5.2",
    llm_api_key_env: str = "OPENAI_API_KEY",
    llm_client: Any | None = None,
    llm_temperature: float | None = 0.1,
    llm_top_p: float | None = None,
    guardrail_llm_provider: str = "openai",
    guardrail_llm_model: str = "gpt-4.1-mini",
    guardrail_llm_api_key_env: str = "OPENAI_API_KEY",
    guardrail_llm_client: Any | None = None,
    commodity_llm_provider: str = "openai",
    commodity_llm_model: str = "gpt-5.2",
    commodity_llm_api_key_env: str = "OPENAI_API_KEY",
    commodity_llm_client: Any | None = None,
    commodity_llm_temperature: float | None = 0.0,
) -> dict[str, object]:
    guardrail_provider = guardrail_llm_provider or llm_provider
    commodity_provider = commodity_llm_provider or llm_provider

    if llm_client is None:
        llm_client = os.environ[llm_api_key_env]

    if parser_client is None and parser_provider == llm_provider:
        parser_client = llm_client
    if guardrail_llm_client is None and guardrail_provider == llm_provider:
        guardrail_llm_client = llm_client
    if commodity_llm_client is None and commodity_provider == llm_provider:
        commodity_llm_client = llm_client

    if parser_client is None and parser_api_key_env:
        parser_client = os.environ[parser_api_key_env]
    if guardrail_llm_client is None:
        guardrail_llm_client = os.environ[guardrail_llm_api_key_env or llm_api_key_env]
    if commodity_llm_client is None:
        commodity_llm_client = os.environ[commodity_llm_api_key_env or llm_api_key_env]

    parser = Parser(provider=parser_provider, model=parser_model, client=parser_client)
    guardrail_llm = LLM(
        provider=guardrail_provider,
        model=guardrail_llm_model,
        structured_output=OfferGuardrailCheck,
        system_prompt=GUARDRAIL_SYSTEM_PROMPT,
        client=guardrail_llm_client,
    )
    extraction_llm = LLM(
        provider=llm_provider,
        model=llm_model,
        temperature=llm_temperature,
        top_p=llm_top_p,
        structured_output=ProcurementRequestForm,
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        client=llm_client,
    )
    commodity_llm = LLM(
        provider=commodity_provider,
        model=commodity_llm_model,
        temperature=commodity_llm_temperature,
        structured_output=CommodityGroupClassification,
        system_prompt=COMMODITY_CLASSIFIER_SYSTEM_PROMPT,
        client=commodity_llm_client,
    )

    parsed_text = parser.parse(input_pdf, approach=parser_approach)

    guardrail_output = guardrail_llm.call(parsed_text).output
    if not isinstance(guardrail_output, OfferGuardrailCheck):
        raise RuntimeError("Guardrail LLM did not return the expected schema output.")
    if not guardrail_output.is_vendor_offer:
        raise OfferValidationError("Document is not a vendor offer.")

    form_output = extraction_llm.call(parsed_text).output
    if not isinstance(form_output, ProcurementRequestForm):
        raise RuntimeError("Extraction LLM did not return the expected schema output.")

    commodity_output = commodity_llm.call(build_commodity_classification_prompt(form_output)).output
    if not isinstance(commodity_output, CommodityGroupClassification):
        raise RuntimeError("Commodity classifier did not return the expected schema output.")

    commodity_data, commodity_warnings = _resolve_commodity_group(commodity_output)
    title = _build_title(form_output, commodity_data)
    data = {
        **form_output.model_dump(mode="json"),
        "title": title,
        **commodity_data,
    }
    warnings = _build_warnings(form_output, title, commodity_warnings)

    return {
        "data": data,
        "meta": {
            "parser": f"{parser_provider}/{parser_model}",
            "extraction_llm": f"{llm_provider}/{llm_model}",
            "guardrail_llm": f"{guardrail_provider}/{guardrail_llm_model}",
            "commodity_llm": f"{commodity_provider}/{commodity_llm_model}",
        },
        "warnings": warnings,
    }


def _resolve_commodity_group(
    commodity_output: CommodityGroupClassification,
) -> tuple[dict[str, str | None], list[str]]:
    commodity_group_id = commodity_output.commodity_group_id
    if commodity_group_id is None:
        return _empty_commodity_data(), ["Commodity group could not be determined from the extracted request."]

    commodity_group = get_commodity_group_by_id(commodity_group_id)
    if commodity_group is None:
        return _empty_commodity_data(), ["Commodity classifier returned a commodity group outside the supported list."]
    return {
        "commodity_group_id": commodity_group["id"],
        "commodity_category": commodity_group["category"],
        "commodity_group": commodity_group["commodity_group"],
    }, []


def _empty_commodity_data() -> dict[str, str | None]:
    return {
        "commodity_group_id": None,
        "commodity_category": None,
        "commodity_group": None,
    }


def _build_warnings(
    form: ProcurementRequestForm,
    title: str,
    commodity_warnings: list[str],
) -> list[str]:
    warnings = list(commodity_warnings)
    if form.requestor_name is None:
        warnings.append("The document does not explicitly name the requestor.")
    if not title.strip():
        warnings.append("The document does not explicitly state a short request title.")
    if form.department is None:
        warnings.append("The document does not explicitly state a requestor department.")
    if form.vendor_vat_id is None:
        warnings.append("The document does not explicitly state a vendor VAT ID.")
    if not form.order_lines:
        warnings.append("No explicit order lines could be extracted from the document.")
    if form.total_cost is None:
        warnings.append("The document does not provide enough explicit information for a total cost excluding VAT.")
    if form.total_cost_incl_vat is None:
        warnings.append("The document does not provide enough explicit information for a total cost including VAT.")
    return warnings


def _build_title(
    form: ProcurementRequestForm,
    commodity_data: dict[str, str | None],
) -> str:
    explicit_title = (form.title or "").strip()
    if explicit_title:
        return explicit_title

    line_descriptions = [
        (line.description or "").strip()
        for line in form.order_lines
        if (line.description or "").strip()
    ]
    if len(line_descriptions) == 1:
        return line_descriptions[0]

    commodity_group = (commodity_data.get("commodity_group") or "").strip()
    if commodity_group:
        return commodity_group

    if line_descriptions:
        return line_descriptions[0]

    vendor_name = (form.vendor_name or "").strip()
    if vendor_name:
        return f"Vendor offer from {vendor_name}"

    return "Procurement Request"
