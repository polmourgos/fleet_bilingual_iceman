"""Transactional domain services. SQL identifiers come only from fixed allow-lists."""
from .db import connect
from .movement_numbers import next_movement_number

VEHICLE_FIELDS = {"plate", "brand", "vtype", "purpose", "photo_path"}
DRIVER_FIELDS = {"name", "surname", "notes"}
MOVEMENT_FIELDS = {"vehicle_id", "driver_id", "date", "start_km", "end_km", "route", "purpose"}


def _bump_version(conn):
    result = conn.execute(
        "UPDATE app_metadata SET value = value + 1 WHERE key = %s",
        ("data_version",),
    )
    if result.rowcount != 1:
        raise RuntimeError("data_version metadata is missing; initialize the server database first")


def list_records(table: str, limit: int = 200):
    if table not in {"vehicles", "drivers", "movements"}:
        raise ValueError("Unsupported table")
    order = {"vehicles": "plate", "drivers": "surname, name", "movements": "movement_number DESC"}[table]
    with connect() as conn:
        return conn.execute(
            f"SELECT * FROM {table} ORDER BY {order} LIMIT %s", (limit,)
        ).fetchall()


def get_record(table: str, record_id: int):
    if table not in {"vehicles", "drivers", "movements"}:
        raise ValueError("Unsupported table")
    with connect() as conn:
        return conn.execute(f"SELECT * FROM {table} WHERE id = %s", (record_id,)).fetchone()


def create_record(table: str, values: dict):
    allowed = {"vehicles": VEHICLE_FIELDS, "drivers": DRIVER_FIELDS}
    if table not in allowed:
        raise ValueError("Unsupported create operation")
    fields = [key for key in values if key in allowed[table]]
    if not fields:
        raise ValueError("No fields supplied")
    columns = ", ".join(fields)
    placeholders = ", ".join(["%s"] * len(fields))
    params = tuple(values[key] for key in fields)
    with connect() as conn:
        row = conn.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) RETURNING *", params
        ).fetchone()
        _bump_version(conn)
        return row


def update_record(table: str, record_id: int, values: dict):
    allowed = {"vehicles": VEHICLE_FIELDS, "drivers": DRIVER_FIELDS, "movements": MOVEMENT_FIELDS}
    if table not in allowed:
        raise ValueError("Unsupported update operation")
    fields = [key for key in values if key in allowed[table]]
    if not fields:
        return get_record(table, record_id)
    assignments = [f"{key} = %s" for key in fields]
    if table in {"vehicles", "drivers", "movements"}:
        assignments.append("updated_at = CURRENT_TIMESTAMP")
    params = [values[key] for key in fields] + [record_id]
    with connect() as conn:
        row = conn.execute(
            f"UPDATE {table} SET {', '.join(assignments)} WHERE id = %s RETURNING *",
            tuple(params),
        ).fetchone()
        if row is not None:
            _bump_version(conn)
        return row


def create_movement(values: dict):
    with connect() as conn:
        # Validate references explicitly for a clear client error; FK constraints remain the final guard.
        vehicle = conn.execute("SELECT id FROM vehicles WHERE id = %s", (values["vehicle_id"],)).fetchone()
        driver = conn.execute("SELECT id FROM drivers WHERE id = %s", (values["driver_id"],)).fetchone()
        if vehicle is None or driver is None:
            return None, "vehicle_or_driver_not_found"
        number = next_movement_number(conn)
        row = conn.execute(
            """INSERT INTO movements
               (movement_number, vehicle_id, driver_id, date, start_km, end_km, route, purpose)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING *""",
            (number, values["vehicle_id"], values["driver_id"], values["date"],
             values["start_km"], values.get("end_km"), values.get("route"), values.get("purpose")),
        ).fetchone()
        _bump_version(conn)
        return row, None
