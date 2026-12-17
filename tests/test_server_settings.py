import pytest
from server.settings import get_settings


def test_missing_database_url_fails(monkeypatch):
    monkeypatch.delenv("FLEET_DATABASE_URL", raising=False)
    monkeypatch.setenv("FLEET_JWT_SECRET", "x" * 40)
    with pytest.raises(RuntimeError, match="FLEET_DATABASE_URL"):
        get_settings()


def test_short_jwt_secret_fails(monkeypatch):
    monkeypatch.setenv("FLEET_DATABASE_URL", "postgresql://localhost/fleet")
    monkeypatch.setenv("FLEET_JWT_SECRET", "too-short")
    with pytest.raises(RuntimeError, match="32 characters"):
        get_settings()
