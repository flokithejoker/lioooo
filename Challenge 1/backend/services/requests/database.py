from __future__ import annotations

import os
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATABASE_DIR = PROJECT_ROOT / "database"
DATABASE_PATH = DATABASE_DIR / "procurement.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
OFFERS_DIR = DATABASE_DIR / "offers"


def get_database_path() -> Path:
    raw = os.getenv("PROCUREMENT_DATABASE_PATH", "").strip()
    if raw:
        return Path(raw)
    return DATABASE_PATH


def get_offer_documents_dir() -> Path:
    raw = os.getenv("PROCUREMENT_OFFERS_DIR", "").strip()
    if raw:
        return Path(raw)
    return OFFERS_DIR


def get_offer_document_path(request_id: int) -> Path:
    return get_offer_documents_dir() / f"{request_id}.pdf"


def connect_database() -> sqlite3.Connection:
    database_path = get_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_database() -> Path:
    database_path = get_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    get_offer_documents_dir().mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with connect_database() as connection:
        connection.executescript(schema_sql)

    return database_path
