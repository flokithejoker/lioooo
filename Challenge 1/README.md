# Challenge 1

Minimal procurement intake application with:

- FastAPI backend for PDF offer extraction
- React frontend for request submission

## Current Form Schema

The extraction endpoint returns one final merged form payload. Commodity classification is a separate pipeline step internally, but the resolved commodity fields are part of the final returned form and should be treated as part of the form model.

This schema is also the basis for the local SQLite forms storage implemented in this project.

### Final Form Payload

```json
{
  "requestor_name": "string | null",
  "department": "string | null",
  "title": "string",
  "vendor_name": "string | null",
  "vendor_vat_id": "string | null",
  "commodity_group_id": "string | null",
  "commodity_category": "string | null",
  "commodity_group": "string | null",
  "total_cost": "number | null",
  "total_cost_incl_vat": "number | null",
  "terms": "string | null",
  "order_lines": [
    {
      "description": "string | null",
      "unit_price": "number | null",
      "discount": "string | null",
      "amount": "number | null",
      "unit": "string | null",
      "total_price": "number | null"
    }
  ]
}
```

### Field Overview

| Field | Type | Notes |
|---|---|---|
| `requestor_name` | `string \| null` | Explicit requestor name from the document |
| `department` | `string \| null` | Explicit department from the document |
| `title` | `string` | Short request title; generated when the document does not state one clearly |
| `vendor_name` | `string \| null` | Vendor / offer issuer |
| `vendor_vat_id` | `string \| null` | Explicit VAT ID |
| `commodity_group_id` | `string \| null` | 3-digit ID from the commodity classifier |
| `commodity_category` | `string \| null` | Resolved category from the commodity ID |
| `commodity_group` | `string \| null` | Resolved commodity group from the commodity ID |
| `total_cost` | `number \| null` | Total cost excluding VAT |
| `total_cost_incl_vat` | `number \| null` | Total cost including VAT |
| `terms` | `string \| null` | Short summary of explicit terms and conditions |
| `order_lines` | `ProcurementOrderLine[]` | Ordered line items extracted from the offer |

### Order Line Schema

| Field | Type | Notes |
|---|---|---|
| `description` | `string \| null` | Line item description |
| `unit_price` | `number \| null` | Explicit unit price |
| `discount` | `string \| null` | Explicit line-item discount text |
| `amount` | `number \| null` | Explicit quantity |
| `unit` | `string \| null` | Explicit unit such as `pcs`, `licenses`, `hours` |
| `total_price` | `number \| null` | Explicit line total |

## Backend Endpoint

`POST /api/doc2order/extract`

Returns:

- `data`: final form payload
- `meta`: parser and model metadata
- `warnings`: missing or uncertain extracted fields

`POST /api/requests`

Submit rules:

- Only `department` is optional at the top level.
- Only `discount` is optional on order lines.
- All other fields must be filled before submission.
- `commodity_group_id` is the source of truth. The backend resolves `commodity_category` and `commodity_group` from that ID and ignores mismatched frontend values.
- `order_lines` must contain at least one line.
- Numeric fields must be valid finite numbers.
- `amount` must be greater than `0`.
- Prices and totals must be greater than or equal to `0`.
- `total_cost_incl_vat` must be greater than or equal to `total_cost`.

Success response:

```json
{
  "data": {
    "id": 1,
    "current_status": "Open",
    "created_at": "2026-03-12T10:15:00Z"
  }
}
```

Additional request overview endpoints:

- `GET /api/requests`
- `GET /api/requests/{request_id}`
- `PATCH /api/requests/{request_id}/status`
- `GET /api/requests/{request_id}/pdf`

Submit requests may also include an optional vendor offer PDF. When present, the backend stores it locally as:

- `/Users/peter/lio/Challenge 1/database/offers/{request_id}.pdf`

## Database

Local SQLite database file:

- `/Users/peter/lio/Challenge 1/database/procurement.db`

Schema source:

- `/Users/peter/lio/Challenge 1/database/schema.sql`

Tables:

1. `requests`
Stores the submitted form, resolved commodity fields, the current status, and timestamps.

2. `request_order_lines`
Stores each submitted order line in document/form order using `line_index`.

3. `request_status_history`
Stores every status event. On initial submit, one `Open` status row is always inserted.
