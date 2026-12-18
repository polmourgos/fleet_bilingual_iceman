"""Small synchronous HTTP client for the LAN API.

The desktop GUI keeps this client separate from PDF/printing code. Tokens stay
in memory and are never written to disk by this module.
"""
import json
import urllib.error
import urllib.request


class ApiError(RuntimeError):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class FleetApiClient:
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._token = None
        self._username = None
        self._role = None

    @property
    def authenticated(self) -> bool:
        return bool(self._token)

    @property
    def role(self):
        return self._role

    @property
    def username(self):
        return self._username

    def _request(self, method: str, path: str, payload=None):
        url = f"{self.base_url}{path}"
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else None
        except urllib.error.HTTPError as exc:
            # A 401 means the server no longer accepts this session (expired token,
            # disabled account or invalid credentials). Do not keep a stale token.
            if exc.code == 401:
                self.logout()
            try:
                detail = json.loads(exc.read().decode("utf-8")).get("detail", str(exc))
            except Exception:
                detail = str(exc)
            raise ApiError(exc.code, str(detail)) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ApiError(0, f"Cannot connect to Fleet server: {exc}") from exc

    def login(self, username: str, password: str):
        # Never retain an earlier session if a subsequent login attempt fails.
        self.logout()
        result = self._request("POST", "/api/v1/auth/login", {
            "username": username, "password": password,
        })
        token = result.get("access_token")
        role = result.get("role")
        if not token or role not in {"admin", "operator", "viewer"}:
            raise ApiError(502, "Fleet server returned an invalid login response")
        self._token = token
        self._username = username
        self._role = role
        return result

    def logout(self):
        self._token = None
        self._username = None
        self._role = None

    def health(self):
        return self._request("GET", "/health")

    def sync_version(self):
        return self._request("GET", "/api/v1/sync/version")["version"]

    def list_records(self, resource: str, limit: int = 200, offset: int = 0):
        allowed = {"vehicles", "drivers", "movements", "fuel", "tank", "pump", "purposes", "settings"}
        if resource not in allowed:
            raise ValueError("Unsupported Fleet resource")
        return self._request("GET", f"/api/v1/{resource}?limit={int(limit)}&offset={int(offset)}")

    def get_record(self, resource: str, record_id: int):
        if resource not in {"vehicles", "drivers", "movements", "fuel", "tank", "pump", "purposes"}:
            raise ValueError("Unsupported Fleet resource")
        return self._request("GET", f"/api/v1/{resource}/{int(record_id)}")

    def create_record(self, resource: str, values: dict):
        if resource not in {"vehicles", "drivers", "movements", "fuel", "tank", "pump", "purposes"}:
            raise ValueError("Unsupported Fleet resource")
        return self._request("POST", f"/api/v1/{resource}", values)

    def update_record(self, resource: str, record_id: int, values: dict):
        if resource not in {"vehicles", "drivers", "movements", "fuel", "tank", "purposes", "settings"}:
            raise ValueError("Unsupported Fleet resource")
        return self._request("PATCH", f"/api/v1/{resource}/{int(record_id)}", values)


    def create_fuel_transaction(self, values: dict):
        """Create fuel, tank consumption and optional pump update atomically."""
        return self._request("POST", "/api/v1/fuel/transaction", values)

    def update_pump_reading(self, new_reading: float, notes=None):
        return self._request("POST", "/api/v1/pump/reading", {
            "new_reading": new_reading, "notes": notes,
        })

    def list_users(self):
        """List users through the administrator-only endpoint."""
        return self._request("GET", "/api/v1/admin/users")

    def create_user(self, username: str, password: str, role: str = "operator"):
        """Create a user; the server hashes the password and returns no hash."""
        return self._request("POST", "/api/v1/admin/users", {
            "username": username, "password": password, "role": role,
        })

    def update_user(self, user_id: int, changes: dict):
        """Update a user's role, active state or password."""
        return self._request("PATCH", f"/api/v1/admin/users/{int(user_id)}", changes)
