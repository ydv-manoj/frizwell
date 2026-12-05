"""Read-only access to fizzwell.db.

Writes are blocked three ways:
1. the file is opened with a `mode=ro` URI (SQLite refuses any write),
2. `PRAGMA query_only = ON`,
3. an authorizer that only allows reads (SELECT, READ, FUNCTION, RECURSIVE).
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "fizzwell.db"
MAX_ROWS = 100

_ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
            getattr(sqlite3, "SQLITE_RECURSIVE", 33)}


def _authorizer(action, *_):
    return sqlite3.SQLITE_OK if action in _ALLOWED else sqlite3.SQLITE_DENY


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    conn.set_authorizer(_authorizer)  # set last, so PRAGMA above is allowed
    return conn


def run_select(sql: str) -> dict:
    """Run one read-only query. Returns columns, rows (capped) and row count."""
    with connect() as conn:
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(MAX_ROWS + 1)
    truncated = len(rows) > MAX_ROWS
    return {"columns": cols, "rows": [list(r) for r in rows[:MAX_ROWS]],
            "row_count": min(len(rows), MAX_ROWS), "truncated": truncated}


def describe_schema() -> str:
    """CREATE statements plus row counts and date ranges for each table."""
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
        out = []
        for name, ddl in conn.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"):
            n = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            out.append(f"{ddl};  -- {n} rows")
        out.append("-- orders.order_ts: 2026-07-01 .. 2026-09-30 (UK local time); "
                   "ad_spend_daily.date: 2026-07-01 .. 2026-09-30")
    return "\n".join(out)
