import io
import json
import pytest

from client.api_client import ApiError, FleetApiClient


class FakeResponse:
    def __init__(self, value):
        self.value = value
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return json.dumps(self.value).encode("utf-8")


def test_login_stores_token_and_role(monkeypatch):
    import client.api_client as module
    monkeypatch.setattr(
        module.urllib.request, "urlopen",
        lambda request, timeout: FakeResponse({
            "access_token": "test-token", "role": "operator", "token_type": "bearer"
        }),
    )
    client = FleetApiClient("http://127.0.0.1:8000")
    result = client.login("operator", "secret")
    assert result["role"] == "operator"
    assert client.authenticated
    assert client.role == "operator"


def test_logout_clears_session(monkeypatch):
    import client.api_client as module
    monkeypatch.setattr(
        module.urllib.request, "urlopen",
        lambda request, timeout: FakeResponse({
            "access_token": "test-token", "role": "admin", "token_type": "bearer"
        }),
    )
    client = FleetApiClient("http://127.0.0.1:8000")
    client.login("admin", "secret")
    client.logout()
    assert not client.authenticated
    assert client.role is None


def test_client_rejects_unknown_resources_without_network():
    client = FleetApiClient("http://127.0.0.1:8000")
    with pytest.raises(ValueError):
        client.list_records("users")


def test_client_maps_connection_errors_to_api_error(monkeypatch):
    import urllib.error
    import client.api_client as module
    def fail(*args, **kwargs):
        raise urllib.error.URLError("offline")
    monkeypatch.setattr(module.urllib.request, "urlopen", fail)
    client = FleetApiClient("http://127.0.0.1:8000")
    with pytest.raises(ApiError) as error:
        client.health()
    assert error.value.status_code == 0



def test_list_records_sends_limit_and_offset(monkeypatch):
    import client.api_client as module

    captured = {}
    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        return FakeResponse([{"id": 1}])

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    client = FleetApiClient("http://127.0.0.1:8000")
    assert client.list_records("vehicles", limit=50, offset=100) == [{"id": 1}]
    assert captured["url"].endswith("/api/v1/vehicles?limit=50&offset=100")



def test_failed_relogin_clears_previous_session(monkeypatch):
    import urllib.error
    import client.api_client as module

    def fake_urlopen(request, timeout):
        if request.full_url.endswith("/api/v1/auth/login"):
            raise urllib.error.HTTPError(
                request.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"detail":"bad login"}')
            )
        return FakeResponse({"status": "ok", "database": "connected"})

    monkeypatch.setattr(module.urllib.request, "urlopen", fake_urlopen)
    client = FleetApiClient("http://127.0.0.1:8000")
    client._token = "old-token"
    client._username = "old-user"
    client._role = "admin"

    with pytest.raises(ApiError):
        client.login("wrong", "password")

    assert not client.authenticated
    assert client.username is None
    assert client.role is None


def test_login_rejects_malformed_server_response(monkeypatch):
    import client.api_client as module
    monkeypatch.setattr(
        module.urllib.request, "urlopen",
        lambda request, timeout: FakeResponse({"access_token": "token", "role": "root"}),
    )
    client = FleetApiClient("http://127.0.0.1:8000")
    with pytest.raises(ApiError) as error:
        client.login("user", "password")
    assert error.value.status_code == 502
    assert not client.authenticated


def test_atomic_fuel_and_pump_methods_use_dedicated_endpoints(monkeypatch):
    client = FleetApiClient("http://127.0.0.1:8000")
    calls = []
    def fake_request(method, path, payload=None):
        calls.append((method, path, payload))
        return {"ok": True}
    monkeypatch.setattr(client, "_request", fake_request)
    assert client.create_fuel_transaction({"vehicle_id": 1}) == {"ok": True}
    assert client.update_pump_reading(100, "manual") == {"ok": True}
    assert calls == [
        ("POST", "/api/v1/fuel/transaction", {"vehicle_id": 1}),
        ("POST", "/api/v1/pump/reading", {"new_reading": 100, "notes": "manual"}),
    ]

def test_unauthorized_response_clears_expired_session(monkeypatch):
    import urllib.error
    import client.api_client as module
    def unauthorized(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"detail":"Invalid or expired token"}'))
    monkeypatch.setattr(module.urllib.request, "urlopen", unauthorized)
    client = FleetApiClient("http://127.0.0.1:8000")
    client._token, client._username, client._role = "expired", "operator", "operator"
    with pytest.raises(ApiError) as error:
        client.sync_version()
    assert error.value.status_code == 401
    assert not client.authenticated
    assert client.username is None
    assert client.role is None