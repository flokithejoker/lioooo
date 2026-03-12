PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requestor_name TEXT NOT NULL,
  department TEXT NULL,
  title TEXT NOT NULL,
  vendor_name TEXT NOT NULL,
  vendor_vat_id TEXT NOT NULL,
  commodity_group_id TEXT NOT NULL,
  commodity_category TEXT NOT NULL,
  commodity_group TEXT NOT NULL,
  total_cost REAL NOT NULL,
  total_cost_incl_vat REAL NOT NULL,
  terms TEXT NOT NULL,
  current_status TEXT NOT NULL DEFAULT 'Open' CHECK (current_status IN ('Open', 'In Progress', 'Closed')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS request_order_lines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  request_id INTEGER NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
  line_index INTEGER NOT NULL,
  description TEXT NOT NULL,
  unit_price REAL NOT NULL,
  discount TEXT NULL,
  amount REAL NOT NULL,
  unit TEXT NOT NULL,
  total_price REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS request_status_history (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  request_id INTEGER NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Closed')),
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_requests_current_status
  ON requests (current_status);

CREATE INDEX IF NOT EXISTS idx_request_order_lines_request_id_line_index
  ON request_order_lines (request_id, line_index);

CREATE INDEX IF NOT EXISTS idx_request_status_history_request_id_created_at
  ON request_status_history (request_id, created_at);
