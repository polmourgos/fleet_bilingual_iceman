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


def test_role_policy_viewer_is_read_only():
    from fastapi import HTTPException
    from server.main import require_roles
    check_write = require_roles("admin", "operator")
    with pytest.raises(HTTPException) as exc:
        check_write(user={"role": "viewer"})
    assert exc.value.status_code == 403
    check_read = require_roles("admin", "operator", "viewer")
    assert check_read(user={"role": "viewer"})["role"] == "viewer"
