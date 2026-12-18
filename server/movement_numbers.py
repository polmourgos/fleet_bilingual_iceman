"""Concurrency-safe movement numbering using a PostgreSQL sequence."""
from .db import connect


def _number_from_row(row) -> int:
    """Support both dict_row connections and ordinary tuple-row cursors."""
    if isinstance(row, dict):
        return int(row["number"])
    return int(row[0])


def next_movement_number(conn=None) -> int:
    if conn is not None:
        row = conn.execute("SELECT nextval('movement_number_seq') AS number").fetchone()
        return _number_from_row(row)
    with connect() as owned:
        row = owned.execute("SELECT nextval('movement_number_seq') AS number").fetchone()
        return _number_from_row(row)


def synchronize_sequence(conn, imported_max: int = 0, legacy_counter: int = 0) -> int:
    row = conn.execute(
        "SELECT setval('movement_number_seq', GREATEST(%s, %s, 1), true) AS value",
        (int(imported_max), int(legacy_counter)),
    ).fetchone()
    return int(row["value"])
