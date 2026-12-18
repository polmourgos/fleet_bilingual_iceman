"""One-time, guarded SQLite -> PostgreSQL importer with count and digest checks.

Run only against a fresh PostgreSQL fleet schema after taking a SQLite backup:
    python -m server.import_sqlite --source path/to/fleet.db --confirm-empty

This tool never modifies the SQLite source. It refuses to import into non-empty
domain tables and validates every imported table before committing.
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from .db import connect
from .movement_numbers import synchronize_sequence

# Explicit allow-list: never import arbitrary SQLite table or column names.
TABLES = {
    "vehicles": ("id", "plate", "brand", "vtype", "purpose", "photo_path", "created_at", "updated_at"),
    "drivers": ("id", "name", "surname", "notes", "created_at", "updated_at"),
    "movements": ("id", "movement_number", "vehicle_id", "driver_id", "date", "start_km", "end_km", "route", "purpose", "created_at", "updated_at"),
    "fuel": ("id", "vehicle_id", "driver_id", "date", "liters", "mileage", "cost", "created_at"),
    "tank": ("id", "date", "liters", "type", "notes", "created_at"),
    "pump": ("id", "date", "reading", "liters_dispensed", "vehicle_plate", "driver_name", "notes", "created_at"),
    "purposes": ("id", "name", "description", "category", "active", "created_at", "updated_at"),
    "system_settings": ("id", "setting_name", "setting_value", "notes", "updated_at"),
}


def digest_rows(rows):
    digest = hashlib.sha256()
    for row in rows:
        encoded = json.dumps(list(row), ensure_ascii=False, sort_keys=False, separators=(",", ":"), default=str).encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.hexdigest()


def read_source(source_path):
    source = sqlite3.connect(f"file:{Path(source_path).resolve()}?mode=ro", uri=True)
    source.row_factory = sqlite3.Row
    data = {}
    try:
        for table, columns in TABLES.items():
            present = source.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()
            if not present:
                raise RuntimeError(f"Source database is missing table: {table}")
            actual = {row["name"] for row in source.execute(f"PRAGMA table_info({table})")}
            missing = set(columns) - actual
            if missing:
                raise RuntimeError(f"Source table {table} is missing columns: {sorted(missing)}")
            quoted = ", ".join(f'"{column}"' for column in columns)
            rows = source.execute(f'SELECT {quoted} FROM "{table}" ORDER BY id').fetchall()
            data[table] = [tuple(row[column] for column in columns) for row in rows]
    finally:
        source.close()
    return data


def import_data(source_path):
    data = read_source(source_path)
    with connect() as target:
        with target.transaction():
            target.execute("SET CONSTRAINTS ALL DEFERRED")
            for table in TABLES:
                count = target.execute(f'SELECT COUNT(*) AS n FROM "{table}"').fetchone()["n"]
                if count:
                    raise RuntimeError(f"Target table {table} is not empty; refusing partial/duplicate import")

            # Parent tables first; dependent rows follow.
            for table, columns in TABLES.items():
                rows = data[table]
                if not rows:
                    continue
                names = ", ".join(f'"{c}"' for c in columns)
                placeholders = ", ".join(["%s"] * len(columns))
                target.cursor().executemany(
                    f'INSERT INTO "{table}" ({names}) VALUES ({placeholders})', rows
                )

            # Reset identity sequences so new rows continue after imported IDs.
            for table in TABLES:
                target.execute(
                    "SELECT setval(pg_get_serial_sequence(%s, 'id'), "
                    "COALESCE((SELECT MAX(id) FROM " + table + "), 1), "
                    "EXISTS(SELECT 1 FROM " + table + "))",
                    (table,),
                )

            max_number = max(
                (int(row[1]) for row in data["movements"] if row[1] is not None),
                default=0,
            )
            legacy_counter = 0
            for row in data["system_settings"]:
                if row[1] == "movement_counter":
                    try:
                        legacy_counter = int(row[2])
                    except (TypeError, ValueError):
                        legacy_counter = 0
            synchronize_sequence(target, max_number, legacy_counter)

            # Verify counts and stable row digests before transaction commit.
            for table, columns in TABLES.items():
                expected = data[table]
                names = ", ".join(f'"{c}"' for c in columns)
                actual = target.execute(
                    f'SELECT {names} FROM "{table}" ORDER BY id'
                ).fetchall()
                actual_rows = [tuple(row[column] for column in columns) for row in actual]
                if len(actual_rows) != len(expected):
                    raise RuntimeError(f"Row count mismatch in {table}")
                if digest_rows(actual_rows) != digest_rows(expected):
                    raise RuntimeError(f"Data digest mismatch in {table}")

    return {table: len(rows) for table, rows in data.items()}


def main():
    parser = argparse.ArgumentParser(description="Import an existing SQLite fleet database into PostgreSQL.")
    parser.add_argument("--source", required=True, help="Path to the SQLite fleet.db backup")
    parser.add_argument("--confirm-empty", action="store_true", help="Confirm that the PostgreSQL domain tables are empty")
    args = parser.parse_args()
    if not args.confirm_empty:
        parser.error("Refusing to run without --confirm-empty")
    counts = import_data(args.source)
    print("Import committed and verified:")
    for table, count in counts.items():
        print(f"  {table}: {count} rows")


if __name__ == "__main__":
    main()
