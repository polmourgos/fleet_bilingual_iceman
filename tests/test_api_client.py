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
