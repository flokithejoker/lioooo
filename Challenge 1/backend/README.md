# Procurement Backend

Minimal FastAPI backend for procurement document extraction.

## Run

```bash
uvicorn main:app --reload
```

## Test

```bash
pytest
```

## Endpoints

`POST /api/doc2order/extract`

`POST /api/requests`

`GET /api/requests`

`GET /api/requests/{request_id}`

`PATCH /api/requests/{request_id}/status`

`GET /api/requests/{request_id}/pdf`

The extraction endpoint returns the final merged procurement form payload in `data`.

The submit endpoint validates the final form payload and stores it in the local SQLite database.

The full current form schema is documented in the project README:

- [/Users/peter/lio/Challenge 1/README.md](/Users/peter/lio/Challenge%201/README.md)
