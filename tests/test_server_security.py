import os
import pytest


def configure(monkeypatch):
    monkeypatch.setenv("FLEET_DATABASE_URL", "postgresql://example:example@localhost/example")
    monkeypatch.setenv("FLEET_JWT_SECRET", "test-secret-that-is-long-enough-123456")


def test_password_hash_roundtrip(monkeypatch):
    configure(monkeypatch)
    from server.security import hash_password, verify_password
    hashed = hash_password("correct-horse-battery")
    assert hashed != "correct-horse-battery"
    assert verify_password("correct-horse-battery", hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_minimum_length(monkeypatch):
    configure(monkeypatch)
    from server.security import hash_password
    with pytest.raises(ValueError):
        hash_password("short")


def test_token_roundtrip_and_expiry_configuration(monkeypatch):
    configure(monkeypatch)
    from server.security import create_access_token, decode_access_token
    token = create_access_token("operator1")
    assert decode_access_token(token) == "operator1"
    assert decode_access_token("not-a-token") is None
