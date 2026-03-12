from __future__ import annotations

from services.doc2order.commodity_groups import get_commodity_group_by_id, render_commodity_group_options


def test_get_commodity_group_by_id_returns_expected_entry() -> None:
    entry = get_commodity_group_by_id("014")

    assert entry is not None
    assert entry["category"] == "Facility Management"
    assert entry["commodity_group"] == "Renovations"
    assert get_commodity_group_by_id("999") is None


def test_render_commodity_group_options_contains_expected_entries() -> None:
    options = render_commodity_group_options()

    assert "014 | Facility Management | Renovations" in options
    assert "031 | Information Technology | Software" in options
