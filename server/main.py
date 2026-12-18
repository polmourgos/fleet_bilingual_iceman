"""FastAPI entry point for the LAN edition."""
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from psycopg import IntegrityError
from .db import connect
from .security import create_access_token, decode_access_token, verify_password, hash_password
from . import services
from .schemas import (VehicleCreate, VehicleUpdate, DriverCreate, DriverUpdate, MovementCreate, MovementUpdate, FuelCreate, FuelUpdate, FuelTransactionCreate, TankCreate, TankUpdate, PumpCreate, PumpReadingUpdate, PurposeCreate, PurposeUpdate, SettingUpdate, AdminUserCreate, AdminUserUpdate)

app = FastAPI(title="Fleet Manager LAN API", version="0.3.0")
bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.post("/api/v1/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    with connect() as conn:
        user = conn.execute(
            "SELECT username, password_hash, role, active FROM app_users WHERE username = %s",
            (payload.username,),
        ).fetchone()
    if not user or not user["active"] or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    return LoginResponse(access_token=create_access_token(user["username"]), role=user["role"])


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    username = decode_access_token(credentials.credentials)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    with connect() as conn:
        user = conn.execute(
            "SELECT username, role, active FROM app_users WHERE username = %s",
            (username,),
        ).fetchone()
    if not user or not user["active"]:
        raise HTTPException(status_code=401, detail="User is inactive or missing")
    return user


def require_roles(*roles):
    def dependency(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return dependency


READ_ROLES = ("admin", "operator", "viewer")
WRITE_ROLES = ("admin", "operator")


@app.get("/api/v1/sync/version")
def sync_version(user=Depends(current_user)):
    with connect() as conn:
        row = conn.execute("SELECT value FROM app_metadata WHERE key = %s", ("data_version",)).fetchone()
    if row is None:
        raise HTTPException(status_code=503, detail="Server metadata is not initialized")
    return {"version": row["value"]}


def _get_or_404(table: str, record_id: int):
    row = services.get_record(table, record_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row


def _handle_integrity_error():
    raise HTTPException(status_code=409, detail="The record conflicts with existing data or references")


@app.get("/api/v1/vehicles")
def list_vehicles(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("vehicles", limit, offset)


@app.get("/api/v1/vehicles/{record_id}")
def get_vehicle(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _get_or_404("vehicles", record_id)


@app.post("/api/v1/vehicles", status_code=201)
def create_vehicle(payload: VehicleCreate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        return services.create_record("vehicles", payload.model_dump())
    except IntegrityError:
        _handle_integrity_error()


@app.patch("/api/v1/vehicles/{record_id}")
def update_vehicle(record_id: int, payload: VehicleUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        row = services.update_record("vehicles", record_id, payload.model_dump(exclude_unset=True))
    except IntegrityError:
        _handle_integrity_error()
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row


@app.get("/api/v1/drivers")
def list_drivers(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("drivers", limit, offset)


@app.get("/api/v1/drivers/{record_id}")
def get_driver(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _get_or_404("drivers", record_id)


@app.post("/api/v1/drivers", status_code=201)
def create_driver(payload: DriverCreate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        return services.create_record("drivers", payload.model_dump())
    except IntegrityError:
        _handle_integrity_error()


@app.patch("/api/v1/drivers/{record_id}")
def update_driver(record_id: int, payload: DriverUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        row = services.update_record("drivers", record_id, payload.model_dump(exclude_unset=True))
    except IntegrityError:
        _handle_integrity_error()
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row


@app.get("/api/v1/movements")
def list_movements(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("movements", limit, offset)


@app.get("/api/v1/movements/{record_id}")
def get_movement(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _get_or_404("movements", record_id)


@app.post("/api/v1/movements", status_code=201)
def create_movement(payload: MovementCreate, user=Depends(require_roles(*WRITE_ROLES))):
    row, error = services.create_movement(payload.model_dump())
    if error == "vehicle_or_driver_not_found":
        raise HTTPException(status_code=422, detail="Vehicle or driver does not exist")
    return row


@app.patch("/api/v1/movements/{record_id}")
def update_movement(record_id: int, payload: MovementUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        row, error = services.update_movement(record_id, payload.model_dump(exclude_unset=True))
    except IntegrityError:
        _handle_integrity_error()
    if error == "not_found":
        raise HTTPException(status_code=404, detail="Record not found")
    if error in {"vehicle_not_found", "driver_not_found"}:
        raise HTTPException(status_code=422, detail="Vehicle or driver does not exist")
    if error == "invalid_kilometers":
        raise HTTPException(status_code=422, detail="end_km must be greater than or equal to start_km")
    return row


# Fuel, tank, pump, purposes and settings endpoints
def _extra_list(table: str, limit: int, offset: int):
    return services.list_extra_records(table, limit, offset)


def _extra_get(table: str, record_id: int):
    row = services.get_extra_record(table, record_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row


def _extra_create(table: str, payload):
    try:
        return services.create_extra_record(table, payload.model_dump())
    except services.TankCapacityExceeded as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except IntegrityError:
        _handle_integrity_error()


def _extra_update(table: str, record_id: int, payload):
    try:
        row = services.update_extra_record(
            table, record_id, payload.model_dump(exclude_unset=True)
        )
    except services.TankCapacityExceeded as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except IntegrityError:
        _handle_integrity_error()
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return row


@app.get("/api/v1/fuel")
def list_fuel(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return _extra_list("fuel", limit, offset)


@app.get("/api/v1/fuel/{record_id}")
def get_fuel(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _extra_get("fuel", record_id)


@app.post("/api/v1/fuel", status_code=201)
def create_fuel(payload: FuelCreate, user=Depends(require_roles(*WRITE_ROLES))):
    raise HTTPException(
        status_code=409,
        detail="Create fuel through /api/v1/fuel/transaction so tank consumption stays consistent",
    )




@app.post("/api/v1/fuel/transaction", status_code=201)
def create_fuel_transaction(payload: FuelTransactionCreate, user=Depends(require_roles(*WRITE_ROLES))):
    try:
        result, error = services.create_fuel_transaction(payload.model_dump())
    except IntegrityError:
        _handle_integrity_error()
    if error == "vehicle_or_driver_not_found":
        raise HTTPException(status_code=422, detail="Vehicle or driver does not exist")
    if error == "insufficient_tank":
        raise HTTPException(status_code=409, detail="Insufficient fuel in tank")
    if error == "pump_setting_missing":
        raise HTTPException(status_code=409, detail="Pump current reading setting is missing")
    return result

@app.patch("/api/v1/fuel/{record_id}")
def update_fuel(record_id: int, payload: FuelUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_update("fuel", record_id, payload)


@app.get("/api/v1/tank")
def list_tank(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return _extra_list("tank", limit, offset)


@app.get("/api/v1/tank/{record_id}")
def get_tank(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _extra_get("tank", record_id)


@app.post("/api/v1/tank", status_code=201)
def create_tank(payload: TankCreate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_create("tank", payload)


@app.patch("/api/v1/tank/{record_id}")
def update_tank(record_id: int, payload: TankUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_update("tank", record_id, payload)




@app.post("/api/v1/pump/reading")
def update_shared_pump_reading(payload: PumpReadingUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    result, error = services.update_pump_reading(payload.new_reading, payload.notes)
    if error == "pump_setting_missing":
        raise HTTPException(status_code=409, detail="Pump current reading setting is missing")
    if error == "pump_reading_lower":
        raise HTTPException(status_code=409, detail="New pump reading is lower than the current shared reading")
    if error == "no_change":
        raise HTTPException(status_code=409, detail="Pump reading has not changed")
    return result

@app.get("/api/v1/pump")
def list_pump(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return _extra_list("pump", limit, offset)


@app.get("/api/v1/pump/{record_id}")
def get_pump(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _extra_get("pump", record_id)


@app.post("/api/v1/pump", status_code=201)
def create_pump(payload: PumpCreate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_create("pump", payload)


@app.get("/api/v1/purposes")
def list_purposes(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return _extra_list("purposes", limit, offset)


@app.get("/api/v1/purposes/{record_id}")
def get_purpose(record_id: int, user=Depends(require_roles(*READ_ROLES))):
    return _extra_get("purposes", record_id)


@app.post("/api/v1/purposes", status_code=201)
def create_purpose(payload: PurposeCreate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_create("purposes", payload)


@app.patch("/api/v1/purposes/{record_id}")
def update_purpose(record_id: int, payload: PurposeUpdate, user=Depends(require_roles(*WRITE_ROLES))):
    return _extra_update("purposes", record_id, payload)


@app.get("/api/v1/settings")
def list_settings(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0), user=Depends(require_roles(*READ_ROLES))):
    return _extra_list("system_settings", limit, offset)


@app.patch("/api/v1/settings/{record_id}")
def update_setting(record_id: int, payload: SettingUpdate, user=Depends(require_roles("admin"))):
    return _extra_update("system_settings", record_id, payload)


# Administrator-only user management. Password hashes are never returned.
def _public_user(row):
    return {
        "id": row["id"], "username": row["username"],
        "role": row["role"], "active": row["active"],
        "created_at": row["created_at"],
    }


@app.get("/api/v1/admin/users")
def list_admin_users(user=Depends(require_roles("admin"))):
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, username, role, active, created_at FROM app_users ORDER BY username"
        ).fetchall()
    return [_public_user(row) for row in rows]


@app.post("/api/v1/admin/users", status_code=201)
def create_admin_user(payload: AdminUserCreate, user=Depends(require_roles("admin"))):
    try:
        password_hash = hash_password(payload.password)
        with connect() as conn:
            row = conn.execute(
                """INSERT INTO app_users(username, password_hash, role)
                   VALUES (%s, %s, %s)
                   RETURNING id, username, role, active, created_at""",
                (payload.username, password_hash, payload.role),
            ).fetchone()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")
    return _public_user(row)


@app.patch("/api/v1/admin/users/{user_id}")
def update_admin_user(user_id: int, payload: AdminUserUpdate,
                      user=Depends(require_roles("admin"))):
    changes = payload.model_dump(exclude_unset=True)
    with connect() as conn:
        # Serialize administrator changes so concurrent requests cannot remove
        # the last active administrator.
        conn.execute("LOCK TABLE app_users IN SHARE ROW EXCLUSIVE MODE")
        existing = conn.execute(
            "SELECT id, username, role, active FROM app_users WHERE id = %s FOR UPDATE",
            (user_id,),
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="User not found")

        new_role = changes.get("role", existing["role"])
        new_active = changes.get("active", existing["active"])
        is_self = existing["username"] == user["username"]
        if is_self and (new_role != existing["role"] or new_active != existing["active"]):
            raise HTTPException(status_code=409, detail="You cannot change your own role or deactivate your own account")

        if existing["role"] == "admin" and existing["active"] and (
            new_role != "admin" or not new_active
        ):
            active_admins = conn.execute(
                "SELECT COUNT(*) AS total FROM app_users WHERE role = 'admin' AND active = TRUE"
            ).fetchone()["total"]
            if active_admins <= 1:
                raise HTTPException(status_code=409, detail="At least one active administrator must remain")

        assignments = []
        values = []
        if "role" in changes:
            assignments.append("role = %s")
            values.append(new_role)
        if "active" in changes:
            assignments.append("active = %s")
            values.append(new_active)
        if "password" in changes:
            assignments.append("password_hash = %s")
            values.append(hash_password(changes["password"]))
        if assignments:
            values.append(user_id)
            row = conn.execute(
                f"UPDATE app_users SET {', '.join(assignments)} WHERE id = %s "
                "RETURNING id, username, role, active, created_at",
                tuple(values),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT id, username, role, active, created_at FROM app_users WHERE id = %s",
                (user_id,),
            ).fetchone()
    return _public_user(row)
