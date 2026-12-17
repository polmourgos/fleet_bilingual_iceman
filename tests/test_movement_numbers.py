import os
import pytest


def test_sequence_helper_uses_supplied_connection():
    from server.movement_numbers import next_movement_number
    class FakeConnection:
        def execute(self, sql):
            assert "nextval('movement_number_seq')" in sql
            return self
        def fetchone(self):
            return {"number": 42}
    assert next_movement_number(FakeConnection()) == 42


def test_sequence_integration_when_database_is_configured(monkeypatch):
    database_url = os.environ.get("FLEET_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set FLEET_TEST_DATABASE_URL to run PostgreSQL integration test")
    monkeypatch.setenv("FLEET_DATABASE_URL", database_url)
    monkeypatch.setenv("FLEET_JWT_SECRET", "test-secret-that-is-long-enough-123456")
    from server.db import connect
    from server.movement_numbers import next_movement_number
    with connect() as conn:
        first = next_movement_number(conn)
        second = next_movement_number(conn)
    assert second == first + 1
