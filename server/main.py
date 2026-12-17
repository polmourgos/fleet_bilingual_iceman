"""FastAPI entry point for the LAN edition."""
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from psycopg import IntegrityError
from .db import connect
from .security import create_access_token, decode_access_token, verify_password
from . import services
from .schemas import VehicleCreate, VehicleUpdate, DriverCreate, DriverUpdate, MovementCreate, MovementUpdate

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
def list_vehicles(limit: int = Query(default=200, ge=1, le=500), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("vehicles", limit)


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
def list_drivers(limit: int = Query(default=200, ge=1, le=500), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("drivers", limit)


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
def list_movements(limit: int = Query(default=200, ge=1, le=500), user=Depends(require_roles(*READ_ROLES))):
    return services.list_records("movements", limit)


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
