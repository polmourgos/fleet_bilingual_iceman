import pytest

from client.connection import (
    ConnectionProfile,
    authenticate_lan,
    normalize_server_url,
    profile_from_settings,
    profile_to_settings,
)


@pytest.mark.parametrize("value, expected", [
    ("http://192.168.1.50:8000", "http://192.168.1.50:8000"),
    (" https://fleet.example.local/ ", "https://fleet.example.local"),
    ("http://localhost:8000/", "http://localhost:8000"),
])
def test_normalize_server_url(value, expected):
    assert normalize_server_url(value) == expected


@pytest.mark.parametrize("value", [
    "", "192.168.1.50:8000", "ftp://server", "http://user:pass@server",
    "http://server/api", "http://server?token=abc", "http://server:99999",
])
def test_rejects_invalid_server_urls(value):
    with pytest.raises(ValueError):
        normalize_server_url(value)


def test_default_profile_remains_local_and_has_no_server_secret():
    profile = profile_from_settings({})
    assert profile == ConnectionProfile(mode="local")
    assert profile_to_settings(profile) == {
        "connection_mode": "local", "fleet_server_url": ""
    }


def test_lan_profile_round_trip_stores_only_server_address():
    profile = ConnectionProfile("lan", "http://192.168.1.117:8000").validated()
    settings = profile_to_settings(profile)
    assert settings == {
        "connection_mode": "lan",
        "fleet_server_url": "http://192.168.1.117:8000",
    }
    assert profile_from_settings(settings) == profile
    assert "password" not in settings
    assert "token" not in settings


def test_invalid_mode_is_rejected():
    with pytest.raises(ValueError):
        ConnectionProfile(mode="remote").validated()


def test_authenticate_lan_checks_health_then_logs_in(monkeypatch):
    calls = []

    class FakeApi:
        def __init__(self, base_url, timeout):
            calls.append(("init", base_url, timeout))

        def health(self):
            calls.append(("health",))

        def login(self, username, password):
            calls.append(("login", username, password))

    monkeypatch.setattr("client.connection.FleetApiClient", FakeApi)
    result = authenticate_lan(
        ConnectionProfile("lan", "http://192.168.1.117:8000"),
        "operator", "secret", timeout=3,
    )
    assert isinstance(result, FakeApi)
    assert calls == [
        ("init", "http://192.168.1.117:8000", 3),
        ("health",),
        ("login", "operator", "secret"),
    ]


def test_authenticate_lan_never_falls_back_when_server_is_unavailable(monkeypatch):
    class FakeApi:
        def __init__(self, base_url, timeout):
            pass

        def health(self):
            raise RuntimeError("offline")

    monkeypatch.setattr("client.connection.FleetApiClient", FakeApi)
    with pytest.raises(RuntimeError, match="offline"):
        authenticate_lan(ConnectionProfile("lan", "http://192.168.1.117:8000"),
                         "operator", "secret")


def test_existing_gui_only_allows_local_profile_until_repository_migration():
    from client.connection import gui_mode_supported

    assert gui_mode_supported(ConnectionProfile(mode="local")) is True
    assert gui_mode_supported(
        ConnectionProfile("lan", "http://192.168.1.117:8000")
    ) is False


def test_gui_mode_support_rejects_invalid_profile():
    from client.connection import gui_mode_supported

    with pytest.raises(ValueError):
        gui_mode_supported(ConnectionProfile(mode="remote"))
