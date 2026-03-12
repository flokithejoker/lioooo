from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import services.doc2order.pipeline as pipeline_module
from services.doc2order.schemas import (
    CommodityGroupClassification,
    OfferGuardrailCheck,
    ProcurementOrderLine,
    ProcurementRequestForm,
)


def _write_pdf(path: Path) -> None:
    path.write_bytes(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n")


def test_run_pipeline_uses_injected_clients(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    parser_client = object()
    llm_client = object()
    seen: dict[str, object] = {}

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            seen["parser_client"] = client

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        clients: list[object | None] = []

        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            FakeLLM.clients.append(client)
            self.structured_output = structured_output

        def call(self, prompt: str):
            assert prompt
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="This is clearly labeled as a vendor offer.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name="Lukas Heinzmann",
                        title="MacBook Air",
                        vendor_name="Apple",
                        vendor_vat_id="DE258811348",
                        order_lines=[],
                        total_cost=1467.61,
                        total_cost_incl_vat=1759.01,
                        terms="Payment due within 30 days.",
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="029",
                    reasoning="The requested item is computer hardware.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(
        input_pdf=pdf_path,
        parser_client=parser_client,
        llm_client=llm_client,
    )

    assert seen["parser_client"] is parser_client
    assert FakeLLM.clients == [llm_client, llm_client, llm_client]
    assert result["data"]["total_cost"] == 1467.61
    assert result["data"]["total_cost_incl_vat"] == 1759.01
    assert result["data"]["terms"] == "Payment due within 30 days."
    assert result["data"]["commodity_group_id"] == "029"
    assert result["data"]["commodity_category"] == "Information Technology"
    assert result["data"]["commodity_group"] == "Hardware"


def test_run_pipeline_keeps_env_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")
    seen: dict[str, object] = {}

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            seen["parser_client"] = client

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        clients: list[object | None] = []

        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            FakeLLM.clients.append(client)
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="This is clearly a vendor offer.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name=None,
                        title=None,
                        vendor_name="Apple",
                        vendor_vat_id=None,
                        order_lines=[],
                        total_cost=None,
                        total_cost_incl_vat=None,
                        terms=None,
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="029",
                    reasoning="The request is for a laptop device.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert seen["parser_client"] == "openai-key"
    assert FakeLLM.clients == ["openai-key", "openai-key", "openai-key"]
    assert result["data"]["vendor_name"] == "Apple"
    assert result["data"]["title"] == "Hardware"
    assert result["data"]["terms"] is None
    assert result["data"]["total_cost_incl_vat"] is None
    assert "The document does not explicitly state a short request title." not in result["warnings"]


def test_run_pipeline_preserves_null_total_cost(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name="Lukas Heinzmann",
                        title="Adobe Creative Cloud Subscription",
                        vendor_name="Adobe",
                        vendor_vat_id="DE123456789",
                        order_lines=[
                            ProcurementOrderLine(
                                description="Photoshop License",
                                unit_price=200.0,
                                discount=None,
                                amount=5.0,
                                unit="licenses",
                                total_price=1000.0,
                            )
                        ],
                        total_cost=1000.0,
                        total_cost_incl_vat=1190.0,
                        terms="Payment due within 30 days.",
                        department="Marketing",
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="031",
                    reasoning="The offer is for software licenses.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["commodity_group_id"] == "031"
    assert result["data"]["commodity_category"] == "Information Technology"
    assert result["data"]["total_cost"] == 1000.0
    assert result["data"]["total_cost_incl_vat"] == 1190.0
    assert result["data"]["terms"] == "Payment due within 30 days."
    assert result["data"]["order_lines"][0]["total_price"] == 1000.0
    assert result["data"]["order_lines"][0]["discount"] is None


def test_run_pipeline_nulls_unknown_commodity_group(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer from a vendor.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name="Lukas Heinzmann",
                        title="Office plants",
                        vendor_name="Dream in Green GmbH",
                        vendor_vat_id="DE325240530",
                        order_lines=[],
                        total_cost=1847.19,
                        total_cost_incl_vat=None,
                        terms=None,
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id=None,
                    reasoning="No supported commodity group matches clearly enough.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["commodity_group_id"] is None
    assert result["data"]["commodity_category"] is None
    assert result["data"]["commodity_group"] is None
    assert "Commodity group could not be determined from the extracted request." in result["warnings"]
    assert "The document does not provide enough explicit information for a total cost including VAT." in result["warnings"]


def test_run_pipeline_resolves_commodity_group_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer from a vendor.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name=None,
                        title=None,
                        vendor_name="Moos Atelier GmbH",
                        vendor_vat_id="DE123456789",
                        order_lines=[],
                        total_cost=1847.19,
                        total_cost_incl_vat=None,
                        terms=None,
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="043",
                    reasoning="The requested item is a physical branded promotional display piece.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["commodity_group_id"] == "043"
    assert result["data"]["commodity_category"] == "Marketing & Advertising"
    assert result["data"]["commodity_group"] == "Promotional Materials"
    assert result["data"]["title"] == "Promotional Materials"
    assert result["data"]["total_cost_incl_vat"] is None
    assert "Commodity classifier returned a commodity group outside the supported list." not in result["warnings"]

def test_run_pipeline_resolves_renovations_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer from a vendor.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name=None,
                        title=None,
                        vendor_name="Innenausbau Muster GmbH",
                        vendor_vat_id="DE123456789",
                        order_lines=[],
                        total_cost=4705.88,
                        total_cost_incl_vat=5600.0,
                        terms="Offer valid for 14 days.",
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="014",
                    reasoning="The request concerns renovation work in a facility context.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["commodity_group_id"] == "014"
    assert result["data"]["commodity_category"] == "Facility Management"
    assert result["data"]["commodity_group"] == "Renovations"
    assert result["data"]["title"] == "Renovations"
    assert result["data"]["total_cost"] == 4705.88
    assert result["data"]["total_cost_incl_vat"] == 5600.0
    assert result["data"]["terms"] == "Offer valid for 14 days."
    assert "Commodity classifier returned a commodity group outside the supported list." not in result["warnings"]


def test_run_pipeline_builds_title_from_single_order_line(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer from a vendor.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name=None,
                        title=None,
                        vendor_name="Adobe",
                        vendor_vat_id="DE123456789",
                        order_lines=[
                            ProcurementOrderLine(
                                description="Adobe Creative Cloud Subscription",
                                unit_price=200.0,
                                discount=None,
                                amount=5.0,
                                unit="licenses",
                                total_price=1000.0,
                            )
                        ],
                        total_cost=1000.0,
                        total_cost_incl_vat=1190.0,
                        terms=None,
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="031",
                    reasoning="The request is for software licenses.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["title"] == "Adobe Creative Cloud Subscription"
    assert "The document does not explicitly state a short request title." not in result["warnings"]


def test_run_pipeline_rejects_unknown_commodity_group_id(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    class FakeParser:
        def __init__(self, *, provider: str, model: str, client: object | None = None) -> None:
            pass

        def parse(self, _pdf: str | Path, *, approach: str | None = None) -> str:
            return "parsed text"

    class FakeLLM:
        def __init__(
            self,
            *,
            provider: str,
            model: str,
            client: object | None = None,
            temperature: float | None = None,
            top_p: float | None = None,
            structured_output=None,
            system_prompt: str | None = None,
        ) -> None:
            self.structured_output = structured_output

        def call(self, prompt: str):
            if self.structured_output is OfferGuardrailCheck:
                return SimpleNamespace(
                    output=OfferGuardrailCheck(
                        is_vendor_offer=True,
                        reasoning="The document is an explicit offer from a vendor.",
                    )
                )
            if self.structured_output is ProcurementRequestForm:
                return SimpleNamespace(
                    output=ProcurementRequestForm(
                        requestor_name=None,
                        title=None,
                        vendor_name="Vendor GmbH",
                        vendor_vat_id="DE123456789",
                        order_lines=[],
                        total_cost=5600.0,
                        total_cost_incl_vat=None,
                        terms=None,
                        department=None,
                    )
                )
            return SimpleNamespace(
                output=CommodityGroupClassification(
                    commodity_group_id="999",
                    reasoning="This is an invalid ID for test coverage.",
                )
            )

    monkeypatch.setattr(pipeline_module, "Parser", FakeParser)
    monkeypatch.setattr(pipeline_module, "LLM", FakeLLM)

    pdf_path = tmp_path / "offer.pdf"
    _write_pdf(pdf_path)
    result = pipeline_module.run_extraction_pipeline(input_pdf=pdf_path)

    assert result["data"]["commodity_group_id"] is None
    assert result["data"]["commodity_category"] is None
    assert result["data"]["commodity_group"] is None
    assert result["data"]["total_cost_incl_vat"] is None
    assert "Commodity classifier returned a commodity group outside the supported list." in result["warnings"]
