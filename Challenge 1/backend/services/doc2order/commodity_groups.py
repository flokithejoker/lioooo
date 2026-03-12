from __future__ import annotations


COMMODITY_GROUPS: tuple[dict[str, str], ...] = (
    {"id": "001", "category": "General Services", "commodity_group": "Accommodation Rentals"},
    {"id": "002", "category": "General Services", "commodity_group": "Membership Fees"},
    {"id": "003", "category": "General Services", "commodity_group": "Workplace Safety"},
    {"id": "004", "category": "General Services", "commodity_group": "Consulting"},
    {"id": "005", "category": "General Services", "commodity_group": "Financial Services"},
    {"id": "006", "category": "General Services", "commodity_group": "Fleet Management"},
    {"id": "007", "category": "General Services", "commodity_group": "Recruitment Services"},
    {"id": "008", "category": "General Services", "commodity_group": "Professional Development"},
    {"id": "009", "category": "General Services", "commodity_group": "Miscellaneous Services"},
    {"id": "010", "category": "General Services", "commodity_group": "Insurance"},
    {"id": "011", "category": "Facility Management", "commodity_group": "Electrical Engineering"},
    {"id": "012", "category": "Facility Management", "commodity_group": "Facility Management Services"},
    {"id": "013", "category": "Facility Management", "commodity_group": "Security"},
    {"id": "014", "category": "Facility Management", "commodity_group": "Renovations"},
    {"id": "015", "category": "Facility Management", "commodity_group": "Office Equipment"},
    {"id": "016", "category": "Facility Management", "commodity_group": "Energy Management"},
    {"id": "017", "category": "Facility Management", "commodity_group": "Maintenance"},
    {"id": "018", "category": "Facility Management", "commodity_group": "Cafeteria and Kitchenettes"},
    {"id": "019", "category": "Facility Management", "commodity_group": "Cleaning"},
    {"id": "020", "category": "Publishing Production", "commodity_group": "Audio and Visual Production"},
    {"id": "021", "category": "Publishing Production", "commodity_group": "Books/Videos/CDs"},
    {"id": "022", "category": "Publishing Production", "commodity_group": "Printing Costs"},
    {"id": "023", "category": "Publishing Production", "commodity_group": "Software Development for Publishing"},
    {"id": "024", "category": "Publishing Production", "commodity_group": "Material Costs"},
    {"id": "025", "category": "Publishing Production", "commodity_group": "Shipping for Production"},
    {"id": "026", "category": "Publishing Production", "commodity_group": "Digital Product Development"},
    {"id": "027", "category": "Publishing Production", "commodity_group": "Pre-production"},
    {"id": "028", "category": "Publishing Production", "commodity_group": "Post-production Costs"},
    {"id": "029", "category": "Information Technology", "commodity_group": "Hardware"},
    {"id": "030", "category": "Information Technology", "commodity_group": "IT Services"},
    {"id": "031", "category": "Information Technology", "commodity_group": "Software"},
    {"id": "032", "category": "Logistics", "commodity_group": "Courier, Express, and Postal Services"},
    {"id": "033", "category": "Logistics", "commodity_group": "Warehousing and Material Handling"},
    {"id": "034", "category": "Logistics", "commodity_group": "Transportation Logistics"},
    {"id": "035", "category": "Logistics", "commodity_group": "Delivery Services"},
    {"id": "036", "category": "Marketing & Advertising", "commodity_group": "Advertising"},
    {"id": "037", "category": "Marketing & Advertising", "commodity_group": "Outdoor Advertising"},
    {"id": "038", "category": "Marketing & Advertising", "commodity_group": "Marketing Agencies"},
    {"id": "039", "category": "Marketing & Advertising", "commodity_group": "Direct Mail"},
    {"id": "040", "category": "Marketing & Advertising", "commodity_group": "Customer Communication"},
    {"id": "041", "category": "Marketing & Advertising", "commodity_group": "Online Marketing"},
    {"id": "042", "category": "Marketing & Advertising", "commodity_group": "Events"},
    {"id": "043", "category": "Marketing & Advertising", "commodity_group": "Promotional Materials"},
    {"id": "044", "category": "Production", "commodity_group": "Warehouse and Operational Equipment"},
    {"id": "045", "category": "Production", "commodity_group": "Production Machinery"},
    {"id": "046", "category": "Production", "commodity_group": "Spare Parts"},
    {"id": "047", "category": "Production", "commodity_group": "Internal Transportation"},
    {"id": "048", "category": "Production", "commodity_group": "Production Materials"},
    {"id": "049", "category": "Production", "commodity_group": "Consumables"},
    {"id": "050", "category": "Production", "commodity_group": "Maintenance and Repairs"},
)

COMMODITY_GROUPS_BY_ID = {
    item["id"]: item
    for item in COMMODITY_GROUPS
}


def get_commodity_group_by_id(commodity_group_id: str | None) -> dict[str, str] | None:
    if commodity_group_id is None:
        return None
    return COMMODITY_GROUPS_BY_ID.get(commodity_group_id.strip())


def render_commodity_group_options() -> str:
    return "\n".join(
        f"{item['id']} | {item['category']} | {item['commodity_group']}"
        for item in COMMODITY_GROUPS
    )
