"""Concurrency-safe movement numbering using a PostgreSQL sequence."""
from .db import connect


def next_movement_number(conn=None) -> int:
    if conn is not None:
        return int(conn.execute("SELECT nextval('movement_number_seq') AS number").fetchone()["number"])
    with connect() as owned:
        return int(owned.execute("SELECT nextval('movement_number_seq') AS number").fetchone()["number"])


def synchronize_sequence(conn, imported_max: int = 0, legacy_counter: int = 0) -> int:
    row = conn.execute(
        "SELECT setval('movement_number_seq', GREATEST(%s, %s, 1), true) AS value",
        (int(imported_max), int(legacy_counter)),
    ).fetchone()
    return int(row["value"])
