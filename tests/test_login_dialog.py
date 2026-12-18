import pytest

from client.connection import ConnectionProfile
from client.login_dialog import connect_profile


def test_local_connection_does_not_create_api_client():
    profile, api = connect_profile("local")
    assert profile == ConnectionProfile(mode="local")
    assert api is None


def test_lan_connection_authenticates_and_returns_api(monkeypatch):
    calls = []

    class FakeApi:
        pass

    def fake_auth(profile, username, password):
        calls.append((profile, username, password))
        return FakeApi()

    monkeypatch.setattr("client.login_dialog.authenticate_lan", fake_auth)
    profile, api = connect_profile(
        "lan", "http://192.168.1.117:8000", " operator ", "secret"
    )
    assert profile == ConnectionProfile("lan", "http://192.168.1.117:8000")
    assert isinstance(api, FakeApi)
    assert calls == [(profile, "operator", "secret")]


def test_lan_connection_failure_propagates_without_local_fallback(monkeypatch):
    def fail(*args):
        raise RuntimeError("server unavailable")

    monkeypatch.setattr("client.login_dialog.authenticate_lan", fail)
    with pytest.raises(RuntimeError, match="server unavailable"):
        connect_profile("lan", "http://192.168.1.117:8000", "operator", "secret")


def test_unknown_connection_mode_is_rejected():
    with pytest.raises(ValueError):
        connect_profile("remote")
