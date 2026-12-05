import sqlite3

import pytest

from fizzwell import db

WRITES = [
    "INSERT INTO fx_rates VALUES ('2026-10', 1.0)",
    "UPDATE orders SET gross_amount = 0",
    "DELETE FROM customers",
    "DROP TABLE orders",
    "CREATE TABLE x (a)",
    "ATTACH DATABASE ':memory:' AS m",
    "PRAGMA query_only = OFF",
    "WITH t AS (SELECT 1) DELETE FROM orders",
]


@pytest.mark.parametrize("sql", WRITES)
def test_writes_are_rejected(sql):
    with pytest.raises(sqlite3.Error):
        db.run_select(sql)


def test_select_works():
    out = db.run_select("SELECT COUNT(*) FROM orders")
    assert out["rows"] == [[10480]]


def test_row_cap():
    out = db.run_select("SELECT * FROM orders")
    assert out["row_count"] == db.MAX_ROWS and out["truncated"]
