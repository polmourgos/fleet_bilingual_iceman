import pytest
from pydantic import ValidationError


def test_vehicle_plate_is_normalized():
    from server.schemas import VehicleCreate
    assert VehicleCreate(plate="  ab-123  ").plate == "AB-123"


def test_vehicle_rejects_blank_plate():
    from server.schemas import VehicleCreate
    with pytest.raises(ValidationError):
        VehicleCreate(plate="   ")


def test_driver_rejects_blank_name():
    from server.schemas import DriverCreate
    with pytest.raises(ValidationError):
        DriverCreate(name=" ", surname="Example")


def test_movement_rejects_negative_start_km():
    from server.schemas import MovementCreate
    with pytest.raises(ValidationError):
        MovementCreate(vehicle_id=1, driver_id=1, date="2026-12-17", start_km=-1)


def test_movement_rejects_end_before_start():
    from server.schemas import MovementCreate
    with pytest.raises(ValidationError):
        MovementCreate(vehicle_id=1, driver_id=1, date="2026-12-17", start_km=100, end_km=99)


def test_patch_schemas_allow_omitted_fields():
    from server.schemas import VehicleUpdate, DriverUpdate, MovementUpdate
    assert VehicleUpdate().model_dump(exclude_unset=True) == {}
    assert DriverUpdate().model_dump(exclude_unset=True) == {}
    assert MovementUpdate().model_dump(exclude_unset=True) == {}


def test_patch_schemas_preserve_explicit_nulls():
    from server.schemas import VehicleUpdate, DriverUpdate, MovementUpdate
    assert VehicleUpdate(brand=None).model_dump(exclude_unset=True) == {"brand": None}
    assert DriverUpdate(notes=None).model_dump(exclude_unset=True) == {"notes": None}
    assert MovementUpdate(end_km=None).model_dump(exclude_unset=True) == {"end_km": None}


@pytest.mark.parametrize("value", ["17-12-2026", "2026-02-30", "2026/12/17", ""])
def test_movement_rejects_invalid_date(value):
    from server.schemas import MovementCreate
    with pytest.raises(ValidationError):
        MovementCreate(vehicle_id=1, driver_id=1, date=value, start_km=0)


def test_movement_update_rejects_invalid_date():
    from server.schemas import MovementUpdate
    with pytest.raises(ValidationError):
        MovementUpdate(date="2026-02-30")


def test_role_policy_viewer_is_read_only():
    from fastapi import HTTPException
    from server.main import require_roles
    check_write = require_roles("admin", "operator")
    with pytest.raises(HTTPException) as exc:
        check_write(user={"role": "viewer"})
    assert exc.value.status_code == 403
    check_read = require_roles("admin", "operator", "viewer")
    assert check_read(user={"role": "viewer"})["role"] == "viewer"


def test_movement_update_service_locks_row_before_validation(monkeypatch):
    from server import services

    calls = []

    class FakeResult:
        def __init__(self, row=None, rowcount=1):
            self.row = row
            self.rowcount = rowcount
        def fetchone(self):
            return self.row

    class FakeConnection:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def execute(self, query, params=()):
            calls.append((query, params))
            if "SELECT * FROM movements" in query:
                return FakeResult({
                    "id": 8, "vehicle_id": 1, "driver_id": 2, "start_km": 100,
                    "end_km": 150, "date": "2026-12-17", "route": None, "purpose": None,
                })
            if "SELECT id FROM vehicles" in query or "SELECT id FROM drivers" in query:
                return FakeResult({"id": params[0]})
            if "UPDATE movements SET" in query:
                return FakeResult({"id": 8, "start_km": 120, "end_km": 150})
            return FakeResult(rowcount=1)

    monkeypatch.setattr(services, "connect", lambda: FakeConnection())
    row, error = services.update_movement(8, {"start_km": 120})
    assert error is None
    assert row["start_km"] == 120
    assert "FOR UPDATE" in calls[0][0]
    assert any("UPDATE app_metadata" in query for query, _ in calls)


def test_movement_update_rejects_invalid_combined_kilometers(monkeypatch):
    from server import services

    class FakeResult:
        def fetchone(self):
            return {"id": 8, "vehicle_id": 1, "driver_id": 2, "start_km": 100,
                    "end_km": 150, "date": "2026-12-17", "route": None, "purpose": None}

    class FakeConnection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=()): return FakeResult()

    monkeypatch.setattr(services, "connect", lambda: FakeConnection())
    row, error = services.update_movement(8, {"start_km": 160})
    assert row is None
    assert error == "invalid_kilometers"


def test_fuel_requires_positive_liters_and_iso_date():
    from server.schemas import FuelCreate
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        FuelCreate(vehicle_id=1, driver_id=1, date="17-12-2026", liters=20)
    with pytest.raises(ValidationError):
        FuelCreate(vehicle_id=1, driver_id=1, date="2026-12-17", liters=0)


def test_tank_accepts_only_fill_or_consume():
    from server.schemas import TankCreate
    from pydantic import ValidationError
    assert TankCreate(date="2026-12-17", liters=500, type="fill").type == "fill"
    with pytest.raises(ValidationError):
        TankCreate(date="2026-12-17", liters=500, type="other")


def test_purpose_name_is_trimmed_and_cannot_be_blank():
    from server.schemas import PurposeCreate
    from pydantic import ValidationError
    assert PurposeCreate(name="  Συντήρηση  ").name == "Συντήρηση"
    with pytest.raises(ValidationError):
        PurposeCreate(name="   ")


def test_pump_accepts_legacy_datetime_text():
    from server.schemas import PumpCreate
    assert PumpCreate(date="2026-12-17 09:30:00", reading=100, liters_dispensed=20).reading == 100


def test_fuel_transaction_schema_validates_pump_and_tank_override():
    from server.schemas import FuelTransactionCreate, PumpReadingUpdate
    payload = FuelTransactionCreate(
        vehicle_id=1, driver_id=2, date="2026-12-18", liters=30,
        pump_reading=1768812, allow_insufficient_tank=True,
    )
    assert payload.allow_insufficient_tank is True
    assert PumpReadingUpdate(new_reading=1768812, notes="Έλεγχος").new_reading == 1768812
    with pytest.raises(ValidationError):
        FuelTransactionCreate(vehicle_id=1, driver_id=2, date="18-12-2026", liters=30)
    with pytest.raises(ValidationError):
        PumpReadingUpdate(new_reading=-1)


def test_fuel_transaction_service_records_fuel_tank_and_pump_atomically(monkeypatch):
    from server import services
    calls = []
    class Result:
        rowcount = 1
        def __init__(self, row=None): self.row = row
        def fetchone(self): return self.row
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=()):
            calls.append((query, params))
            if query.startswith("SELECT plate FROM vehicles"): return Result({"plate": "ABC-123"})
            if query.startswith("SELECT name, surname FROM drivers"): return Result({"name": "Νίκος", "surname": "Παπαδόπουλος"})
            if "AS balance FROM tank" in query: return Result({"balance": 500.0})
            if "FROM system_settings" in query: return Result({"id": 7, "setting_value": "1000"})
            if "INSERT INTO fuel" in query: return Result({"id": 11})
            if "INSERT INTO tank" in query: return Result({"id": 12})
            return Result()
    monkeypatch.setattr(services, "connect", lambda: Connection())
    result, error = services.create_fuel_transaction({
        "vehicle_id": 1, "driver_id": 2, "date": "2026-12-18",
        "liters": 30, "mileage": 12000, "cost": 50, "pump_reading": 1030,
    })
    assert error is None
    assert result["fuel"]["id"] == 11
    assert result["tank"]["id"] == 12
    assert result["tank_balance"] == 470
    assert result["pump_updated"] is True
    assert any("INSERT INTO pump" in query for query, _ in calls)
    assert any("UPDATE system_settings" in query for query, _ in calls)
    assert any("UPDATE app_metadata" in query for query, _ in calls)
    assert calls[0][0] == "LOCK TABLE tank IN SHARE ROW EXCLUSIVE MODE"


def test_fuel_transaction_service_rejects_insufficient_tank_before_inserts(monkeypatch):
    from server import services
    calls = []
    class Result:
        rowcount = 1
        def __init__(self, row=None): self.row = row
        def fetchone(self): return self.row
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=()):
            calls.append(query)
            if query.startswith("SELECT plate FROM vehicles"): return Result({"plate": "ABC-123"})
            if query.startswith("SELECT name, surname FROM drivers"): return Result({"name": "Νίκος", "surname": "Παπαδόπουλος"})
            if "AS balance FROM tank" in query: return Result({"balance": 5.0})
            return Result()
    monkeypatch.setattr(services, "connect", lambda: Connection())
    result, error = services.create_fuel_transaction({
        "vehicle_id": 1, "driver_id": 2, "date": "2026-12-18", "liters": 30,
    })
    assert result is None
    assert error == "insufficient_tank"
    assert not any("INSERT INTO fuel" in query or "INSERT INTO tank" in query for query in calls)

def test_tank_refill_service_rejects_capacity_overflow_before_insert(monkeypatch):
    from server import services
    calls = []
    class Result:
        def fetchone(self): return {"balance": 9800}
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=()):
            calls.append(query)
            return Result()
    monkeypatch.setattr(services, "connect", lambda: Connection())
    with pytest.raises(services.TankCapacityExceeded):
        services.create_extra_record("tank", {"date": "2026-12-18", "liters": 300, "type": "fill"})
    assert calls[0] == "LOCK TABLE tank IN SHARE ROW EXCLUSIVE MODE"
    assert not any("INSERT INTO" in query for query in calls)


def test_tank_update_service_rejects_capacity_overflow(monkeypatch):
    from server import services
    calls = []
    class Result:
        def __init__(self, row): self.row = row
        def fetchone(self): return self.row
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=()):
            calls.append((query, params))
            if "SELECT * FROM tank" in query:
                return Result({"id": 5, "date": "2026-12-17", "liters": 100, "type": "fill", "notes": None})
            if "AS balance FROM tank WHERE id <>" in query:
                return Result({"balance": 9900})
            return Result(None)
    monkeypatch.setattr(services, "connect", lambda: Connection())
    with pytest.raises(services.TankCapacityExceeded):
        services.update_extra_record("tank", 5, {"liters": 200})
    assert "FOR UPDATE" in calls[1][0]
    assert not any("UPDATE tank SET" in query for query, _ in calls)