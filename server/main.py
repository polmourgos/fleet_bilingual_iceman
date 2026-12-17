"""FastAPI entry point for the LAN edition's initial authentication/sync service."""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from .db import connect
from .security import create_access_token, decode_access_token, verify_password

app = FastAPI(title="Fleet Manager LAN API", version="0.1.0")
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


@app.get("/api/v1/sync/version")
def sync_version(user=Depends(current_user)):
    with connect() as conn:
        row = conn.execute(
            "SELECT value FROM app_metadata WHERE key = %s", ("data_version",)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=503, detail="Server metadata is not initialized")
    return {"version": row["value"]}
