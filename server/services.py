"""Transactional domain services. SQL identifiers come only from fixed allow-lists."""
from .db import connect
from .movement_numbers import next_movement_number

VEHICLE_FIELDS = {"plate", "brand", "vtype", "purpose", "photo_path"}
DRIVER_FIELDS = {"name", "surname", "notes"}
MOVEMENT_FIELDS = {"vehicle_id", "driver_id", "date", "start_km", "end_km", "route", "purpose"}
TANK_CAPACITY_LITERS = 10000


class TankCapacityExceeded(ValueError):
    """Raised when a tank refill or edit would exceed physical tank capacity."""


def _bump_version(conn):
    result = conn.execute(
        "UPDATE app_metadata SET value = value + 1 WHERE key = %s",
        ("data_version",),
    )
    if result.rowcount != 1:
        raise RuntimeError("data_version metadata is missing; initialize the server database first")


def list_records(table: str, limit: int = 200, offset: int = 0):
    if table not in {"vehicles", "drivers", "movements"}:
        raise ValueError("Unsupported table")
    order = {"vehicles": "plate", "drivers": "surname, name", "movements": "movement_number DESC"}[table]
    with connect() as conn:
        return conn.execute(f"SELECT * FROM {table} ORDER BY {order} LIMIT %s OFFSET %s", (limit, offset)).fetchall()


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
    allowed = {"vehicles": VEHICLE_FIELDS, "drivers": DRIVER_FIELDS}
    if table not in allowed:
        raise ValueError("Use the specialized movement update service for movements")
    fields = [key for key in values if key in allowed[table]]
    with connect() as conn:
        if not fields:
            return conn.execute(f"SELECT * FROM {table} WHERE id = %s", (record_id,)).fetchone()
        assignments = [f"{key} = %s" for key in fields]
        assignments.append("updated_at = CURRENT_TIMESTAMP")
        params = [values[key] for key in fields] + [record_id]
        row = conn.execute(
            f"UPDATE {table} SET {', '.join(assignments)} WHERE id = %s RETURNING *",
            tuple(params),
        ).fetchone()
        if row is not None:
            _bump_version(conn)
        return row


def create_movement(values: dict):
    with connect() as conn:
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


def update_movement(record_id: int, values: dict):
    """Lock, validate and update a movement atomically to prevent lost invariant checks."""
    fields = [key for key in values if key in MOVEMENT_FIELDS]
    with connect() as conn:
        existing = conn.execute(
            "SELECT * FROM movements WHERE id = %s FOR UPDATE", (record_id,)
        ).fetchone()
        if existing is None:
            return None, "not_found"
        if not fields:
            return existing, None

        merged = dict(existing)
        merged.update(values)
        if merged["end_km"] is not None and merged["end_km"] < merged["start_km"]:
            return None, "invalid_kilometers"

        if "vehicle_id" in fields:
            vehicle = conn.execute(
                "SELECT id FROM vehicles WHERE id = %s", (merged["vehicle_id"],)
            ).fetchone()
            if vehicle is None:
                return None, "vehicle_not_found"
        if "driver_id" in fields:
            driver = conn.execute(
                "SELECT id FROM drivers WHERE id = %s", (merged["driver_id"],)
            ).fetchone()
            if driver is None:
                return None, "driver_not_found"

        assignments = [f"{key} = %s" for key in fields]
        assignments.append("updated_at = CURRENT_TIMESTAMP")
        params = [values[key] for key in fields] + [record_id]
        row = conn.execute(
            f"UPDATE movements SET {', '.join(assignments)} WHERE id = %s RETURNING *",
            tuple(params),
        ).fetchone()
        _bump_version(conn)
        return row, None


# Additional domain tables. Identifiers are fixed here and never accepted from clients.
EXTRA_FIELDS = {
    "fuel": {"vehicle_id", "driver_id", "date", "liters", "mileage", "cost"},
    "tank": {"date", "liters", "type", "notes"},
    "pump": {"date", "reading", "liters_dispensed", "vehicle_plate", "driver_name", "notes"},
    "purposes": {"name", "description", "category", "active"},
    "system_settings": {"setting_value", "notes"},
}
EXTRA_ORDER = {
    "fuel": "date DESC, id DESC",
    "tank": "date DESC, id DESC",
    "pump": "date DESC, id DESC",
    "purposes": "name",
    "system_settings": "setting_name",
}


def list_extra_records(table: str, limit: int = 200, offset: int = 0):
    if table not in EXTRA_FIELDS:
        raise ValueError("Unsupported table")
    with connect() as conn:
        return conn.execute(
            f'SELECT * FROM "{table}" ORDER BY {EXTRA_ORDER[table]} LIMIT %s OFFSET %s', (limit, offset)
        ).fetchall()


def get_extra_record(table: str, record_id: int):
    if table not in EXTRA_FIELDS:
        raise ValueError("Unsupported table")
    with connect() as conn:
        return conn.execute(
            f'SELECT * FROM "{table}" WHERE id = %s', (record_id,)
        ).fetchone()


def create_extra_record(table: str, values: dict):
    if table not in EXTRA_FIELDS:
        raise ValueError("Unsupported table")
    fields = [key for key in values if key in EXTRA_FIELDS[table]]
    if not fields:
        raise ValueError("No fields supplied")
    columns = ", ".join(f'"{key}"' for key in fields)
    placeholders = ", ".join(["%s"] * len(fields))
    with connect() as conn:
        if table == "tank":
            conn.execute("LOCK TABLE tank IN SHARE ROW EXCLUSIVE MODE")
            if values.get("type") == "fill":
                balance = conn.execute("SELECT COALESCE(SUM(CASE WHEN type = 'fill' THEN liters ELSE -liters END), 0) AS balance FROM tank").fetchone()
                if float(balance["balance"] or 0) + float(values["liters"]) > TANK_CAPACITY_LITERS:
                    raise TankCapacityExceeded("Tank capacity of 10000 litres would be exceeded")
        row = conn.execute(
            f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders}) RETURNING *',
            tuple(values[key] for key in fields),
        ).fetchone()
        _bump_version(conn)
        return row


def update_extra_record(table: str, record_id: int, values: dict):
    if table not in EXTRA_FIELDS:
        raise ValueError("Unsupported table")
    fields = [key for key in values if key in EXTRA_FIELDS[table]]
    with connect() as conn:
        if table == "tank":
            conn.execute("LOCK TABLE tank IN SHARE ROW EXCLUSIVE MODE")
            current = conn.execute("SELECT * FROM tank WHERE id = %s FOR UPDATE", (record_id,)).fetchone()
            if current is None: return None
            if "type" in values or "liters" in values:
                balance = conn.execute("SELECT COALESCE(SUM(CASE WHEN type = 'fill' THEN liters ELSE -liters END), 0) AS balance FROM tank WHERE id <> %s", (record_id,)).fetchone()
                new_type = values.get("type", current["type"])
                new_liters = values.get("liters", current["liters"])
                if new_type == "fill" and float(balance["balance"] or 0) + float(new_liters) > TANK_CAPACITY_LITERS:
                    raise TankCapacityExceeded("Tank capacity of 10000 litres would be exceeded")
        if not fields:
            return conn.execute(
                f'SELECT * FROM "{table}" WHERE id = %s', (record_id,)
            ).fetchone()
        assignments = [f'"{key}" = %s' for key in fields]
        if table in {"purposes", "system_settings"}:
            assignments.append("updated_at = CURRENT_TIMESTAMP")
        row = conn.execute(
            f'UPDATE "{table}" SET {", ".join(assignments)} WHERE id = %s RETURNING *',
            tuple([values[key] for key in fields] + [record_id]),
        ).fetchone()
        if row is not None:
            _bump_version(conn)
        return row


def create_fuel_transaction(values: dict):
    """Atomically record vehicle fuel, tank consumption and an optional pump update."""
    with connect() as conn:
        # Serialize all tank balance mutations so concurrent refills/dispenses cannot
        # both validate against the same stale balance.
        conn.execute("LOCK TABLE tank IN SHARE ROW EXCLUSIVE MODE")
        vehicle = conn.execute("SELECT plate FROM vehicles WHERE id = %s", (values["vehicle_id"],)).fetchone()
        driver = conn.execute("SELECT name, surname FROM drivers WHERE id = %s", (values["driver_id"],)).fetchone()
        if vehicle is None or driver is None:
            return None, "vehicle_or_driver_not_found"
        balance_row = conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN type = 'fill' THEN liters ELSE -liters END), 0) AS balance FROM tank"
        ).fetchone()
        tank_balance = float(balance_row["balance"] or 0)
        liters = float(values["liters"])
        if tank_balance < liters and not values.get("allow_insufficient_tank", False):
            return None, "insufficient_tank"
        setting = None
        current_reading = None
        if values.get("pump_reading") is not None:
            setting = conn.execute(
                "SELECT id, setting_value FROM system_settings WHERE setting_name = %s FOR UPDATE",
                ("pump_current_reading",),
            ).fetchone()
            if setting is None:
                return None, "pump_setting_missing"
            current_reading = float(setting["setting_value"] or 0)
        fuel = conn.execute(
            """INSERT INTO fuel (vehicle_id, driver_id, date, liters, mileage, cost)
               VALUES (%s, %s, %s, %s, %s, %s) RETURNING *""",
            (values["vehicle_id"], values["driver_id"], values["date"], liters,
             values.get("mileage"), values.get("cost", 0)),
        ).fetchone()
        tank = conn.execute(
            """INSERT INTO tank (date, liters, type, notes)
               VALUES (%s, %s, 'consume', %s) RETURNING *""",
            (values["date"], liters, f"Ανεφοδιασμός {vehicle['plate']}"),
        ).fetchone()
        pump_updated = False
        if values.get("pump_reading") is not None:
            new_reading = float(values["pump_reading"])
            delta = new_reading - current_reading
            if delta >= 0 and abs(delta - liters) <= 1.0:
                conn.execute(
                    """INSERT INTO pump (date, reading, liters_dispensed, vehicle_plate, driver_name, notes)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (values["date"], new_reading, delta, vehicle["plate"],
                     f"{driver['name']} {driver['surname']}", f"Ανεφοδιασμός {vehicle['plate']} - {liters:.1f}L"),
                )
                conn.execute(
                    "UPDATE system_settings SET setting_value = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                    (str(new_reading), setting["id"]),
                )
                pump_updated = True
        _bump_version(conn)
        return {
            "fuel": fuel, "tank": tank, "tank_balance": tank_balance - liters,
            "pump_updated": pump_updated, "pump_current_reading": current_reading,
        }, None

def update_pump_reading(new_reading: float, notes: str | None = None):
    """Lock and update the shared pump counter while recording its audit row."""
    with connect() as conn:
        setting = conn.execute(
            "SELECT id, setting_value FROM system_settings WHERE setting_name = %s FOR UPDATE",
            ("pump_current_reading",),
        ).fetchone()
        if setting is None:
            return None, "pump_setting_missing"
        current = float(setting["setting_value"] or 0)
        new_value = float(new_reading)
        if new_value < current:
            return None, "pump_reading_lower"
        dispensed = new_value - current
        if dispensed <= 0:
            return {"current_reading": current, "liters_dispensed": 0}, "no_change"
        conn.execute(
            """INSERT INTO pump (date, reading, liters_dispensed, notes)
               VALUES (CURRENT_TIMESTAMP, %s, %s, %s)""",
            (new_value, dispensed, notes or "Ενημέρωση μετρητή αντλίας"),
        )
        conn.execute(
            "UPDATE system_settings SET setting_value = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
            (str(new_value), setting["id"]),
        )
        _bump_version(conn)
        return {"current_reading": new_value, "liters_dispensed": dispensed}, None