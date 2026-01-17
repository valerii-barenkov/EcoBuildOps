# init_db.py
from db import get_conn

SCHEMA = """
CREATE TABLE IF NOT EXISTS waste_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    project_name TEXT NOT NULL,
    site TEXT NOT NULL,
    description TEXT NOT NULL,
    ai_category TEXT,
    quantity REAL NOT NULL DEFAULT 0,
    unit TEXT NOT NULL DEFAULT 'kg'
);

CREATE TABLE IF NOT EXISTS disposal_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    project_name TEXT NOT NULL,
    site TEXT NOT NULL,
    planned_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'DRAFT',
    comment TEXT
);

CREATE TABLE IF NOT EXISTS request_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    waste_id INTEGER NOT NULL,
    FOREIGN KEY (request_id) REFERENCES disposal_requests(id) ON DELETE CASCADE,
    FOREIGN KEY (waste_id) REFERENCES waste_records(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS disposal_acts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    request_id INTEGER NOT NULL,
    carrier TEXT NOT NULL,
    vehicle_plate TEXT NOT NULL,
    actual_date TEXT NOT NULL,
    doc_number TEXT NOT NULL,
    FOREIGN KEY (request_id) REFERENCES disposal_requests(id) ON DELETE RESTRICT
);
"""


def main() -> None:
    with get_conn() as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA)
    print("DB initialized: data/ecobuildops.db")


if __name__ == "__main__":
    main()