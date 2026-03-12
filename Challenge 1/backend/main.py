from __future__ import annotations

import logging
import os

from fastapi import FastAPI

from routes.doc2order import router as doc2order_router
from routes.requests import router as requests_router


if not logging.getLogger().handlers:
    logging.basicConfig(
        level=getattr(logging, os.getenv("DOC2ORDER_LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


app = FastAPI(title="Procurement Backend")
app.include_router(doc2order_router)
app.include_router(requests_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
