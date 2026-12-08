import sqlite3
from importlib.resources import files
from pathlib import Path

from op_tcg_evaluator.models import Card


def get_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    # SQLite leaves foreign keys off by default, per connection.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path) -> None:
    schema = files("op_tcg_evaluator.db").joinpath("schema.sql").read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema)
        # CREATE TABLE IF NOT EXISTS leaves an existing table as it was, so columns added
        # after a database was created are added here.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(cards)")}
        for name, definition in _ADDED_CARD_COLUMNS.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE cards ADD COLUMN {name} {definition}")


_ADDED_CARD_COLUMNS = {
    "has_errata": "INTEGER NOT NULL DEFAULT 0",
    "block": "TEXT",
}


def card_from_row(row: sqlite3.Row) -> Card:
    return Card.model_validate(dict(row))
