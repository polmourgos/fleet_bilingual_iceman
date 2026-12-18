"""Validated request/response schemas for the first LAN domain API."""
import re
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _validate_iso_date(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("date must use YYYY-MM-DD format")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("date must use YYYY-MM-DD format") from exc
    return value


class VehicleCreate(StrictModel):
    plate: str = Field(min_length=1, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    vtype: str | None = Field(default=None, max_length=100)
    purpose: str | None = Field(default=None, max_length=500)
    photo_path: str | None = Field(default=None, max_length=1000)

    @field_validator("plate")
    @classmethod
    def clean_plate(cls, value: str) -> str:
        value = value.strip().upper()
        if not value:
            raise ValueError("plate cannot be blank")
        return value


class VehicleUpdate(StrictModel):
    plate: str | None = Field(default=None, min_length=1, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    vtype: str | None = Field(default=None, max_length=100)
    purpose: str | None = Field(default=None, max_length=500)
    photo_path: str | None = Field(default=None, max_length=1000)

    @field_validator("plate")
    @classmethod
    def clean_plate(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip().upper()
        if not value:
            raise ValueError("plate cannot be blank")
        return value


class DriverCreate(StrictModel):
    name: str = Field(min_length=1, max_length=100)
    surname: str = Field(min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name", "surname")
    @classmethod
    def clean_required_names(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name and surname cannot be blank")
        return value


class DriverUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    surname: str | None = Field(default=None, min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name", "surname")
    @classmethod
    def clean_optional_names(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("name and surname cannot be blank")
        return value


class MovementCreate(StrictModel):
    vehicle_id: int = Field(gt=0)
    driver_id: int = Field(gt=0)
    date: str
    start_km: int = Field(ge=0)
    end_km: int | None = Field(default=None, ge=0)
    route: str | None = Field(default=None, max_length=1000)
    purpose: str | None = Field(default=None, max_length=500)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        return _validate_iso_date(value)

    @model_validator(mode="after")
    def validate_kilometers(self):
        if self.end_km is not None and self.end_km < self.start_km:
            raise ValueError("end_km must be greater than or equal to start_km")
        return self


class MovementUpdate(StrictModel):
    vehicle_id: int | None = Field(default=None, gt=0)
    driver_id: int | None = Field(default=None, gt=0)
    date: str | None = None
    start_km: int | None = Field(default=None, ge=0)
    end_km: int | None = Field(default=None, ge=0)
    route: str | None = Field(default=None, max_length=1000)
    purpose: str | None = Field(default=None, max_length=500)

    @field_validator("vehicle_id", "driver_id", "date", "start_km", mode="before")
    @classmethod
    def reject_null_required_fields(cls, value):
        if value is None:
            raise ValueError("field cannot be null")
        return value

    @field_validator("date")
    @classmethod
    def validate_optional_date(cls, value: str) -> str:
        return _validate_iso_date(value)


class FuelCreate(StrictModel):
    vehicle_id: int = Field(gt=0)
    driver_id: int = Field(gt=0)
    date: str
    liters: float = Field(gt=0)
    mileage: int | None = Field(default=None, ge=0)
    cost: float = Field(default=0, ge=0)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        return _validate_iso_date(value)


class FuelUpdate(StrictModel):
    vehicle_id: int | None = Field(default=None, gt=0)
    driver_id: int | None = Field(default=None, gt=0)
    date: str | None = None
    liters: float | None = Field(default=None, gt=0)
    mileage: int | None = Field(default=None, ge=0)
    cost: float | None = Field(default=None, ge=0)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str | None) -> str | None:
        return _validate_iso_date(value) if value is not None else None


class TankCreate(StrictModel):
    date: str
    liters: float = Field(gt=0)
    type: str
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        return _validate_iso_date(value)

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        if value not in {"fill", "consume"}:
            raise ValueError("type must be fill or consume")
        return value


class TankUpdate(StrictModel):
    date: str | None = None
    liters: float | None = Field(default=None, gt=0)
    type: str | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str | None) -> str | None:
        return _validate_iso_date(value) if value is not None else None

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str | None) -> str | None:
        if value is not None and value not in {"fill", "consume"}:
            raise ValueError("type must be fill or consume")
        return value


class PumpCreate(StrictModel):
    date: str
    reading: float = Field(ge=0)
    liters_dispensed: float = Field(ge=0)
    vehicle_plate: str | None = Field(default=None, max_length=30)
    driver_name: str | None = Field(default=None, max_length=201)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("date cannot be blank")
        return value


class PurposeCreate(StrictModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    category: str = Field(default="general", max_length=50)
    active: int = Field(default=1, ge=0, le=1)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name cannot be blank")
        return value


class PurposeUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, max_length=50)
    active: int | None = Field(default=None, ge=0, le=1)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("name cannot be blank")
        return value


class SettingUpdate(StrictModel):
    setting_value: str = Field(max_length=2000)
    notes: str | None = Field(default=None, max_length=1000)


class FuelTransactionCreate(StrictModel):
    vehicle_id: int = Field(gt=0)
    driver_id: int = Field(gt=0)
    date: str
    liters: float = Field(gt=0)
    mileage: int | None = Field(default=None, ge=0)
    cost: float = Field(default=0, ge=0)
    pump_reading: float | None = Field(default=None, ge=0)
    allow_insufficient_tank: bool = False

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        return _validate_iso_date(value)

class PumpReadingUpdate(StrictModel):
    new_reading: float = Field(ge=0)
    notes: str | None = Field(default=None, max_length=2000)

class AdminUserCreate(StrictModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=256)
    role: str = "operator"

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("username cannot be blank")
        return value

    @field_validator("role")
    @classmethod
    def valid_role(cls, value: str) -> str:
        if value not in {"admin", "operator", "viewer"}:
            raise ValueError("role must be admin, operator or viewer")
        return value


class AdminUserUpdate(StrictModel):
    password: str | None = Field(default=None, min_length=12, max_length=256)
    role: str | None = None
    active: bool | None = None

    @field_validator("role")
    @classmethod
    def valid_optional_role(cls, value: str | None) -> str | None:
        if value is not None and value not in {"admin", "operator", "viewer"}:
            raise ValueError("role must be admin, operator or viewer")
        return value

    @model_validator(mode="after")
    def require_change(self):
        if self.password is None and self.role is None and self.active is None:
            raise ValueError("At least one user field must be changed")
        return self
