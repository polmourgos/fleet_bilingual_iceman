"""Validated request/response schemas for the first LAN domain API."""
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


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
    plate: str = Field(default=None, min_length=1, max_length=30)
    brand: str | None = Field(default=None, max_length=100)
    vtype: str | None = Field(default=None, max_length=100)
    purpose: str | None = Field(default=None, max_length=500)
    photo_path: str | None = Field(default=None, max_length=1000)

    @field_validator("plate")
    @classmethod
    def clean_plate(cls, value):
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
    def clean_required_names(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("name and surname cannot be blank")
        return value


class DriverUpdate(StrictModel):
    name: str = Field(default=None, min_length=1, max_length=100)
    surname: str = Field(default=None, min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name", "surname")
    @classmethod
    def clean_optional_names(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("name and surname cannot be blank")
        return value


class MovementCreate(StrictModel):
    vehicle_id: int = Field(gt=0)
    driver_id: int = Field(gt=0)
    date: str = Field(min_length=8, max_length=30)
    start_km: int = Field(ge=0)
    end_km: int | None = Field(default=None, ge=0)
    route: str | None = Field(default=None, max_length=1000)
    purpose: str | None = Field(default=None, max_length=500)

    @field_validator("date")
    @classmethod
    def validate_date(cls, value):
        from datetime import date
        import re
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("date must use YYYY-MM-DD format")
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("date must use YYYY-MM-DD format") from exc
        return value

    @field_validator("end_km")
    @classmethod
    def validate_end_km(cls, value, info):
        start = info.data.get("start_km")
        if value is not None and start is not None and value < start:
            raise ValueError("end_km must be greater than or equal to start_km")
        return value


class MovementUpdate(StrictModel):
    vehicle_id: int = Field(default=None, gt=0)
    driver_id: int = Field(default=None, gt=0)
    date: str = Field(default=None, min_length=8, max_length=30)
    start_km: int = Field(default=None, ge=0)
    end_km: int | None = Field(default=None, ge=0)
    route: str | None = Field(default=None, max_length=1000)
    purpose: str | None = Field(default=None, max_length=500)

    @field_validator("date")
    @classmethod
    def validate_optional_date(cls, value):
        if value is not None:
            from datetime import date
            import re
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise ValueError("date must use YYYY-MM-DD format")
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("date must use YYYY-MM-DD format") from exc
        return value
