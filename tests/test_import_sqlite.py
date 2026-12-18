"""PostgreSQL integration coverage for the guarded SQLite importer."""
import os
import sqlite3

import pytest


def _make_legacy_database(path):
    conn = sqlite3.connect(path)
    conn.executescript("""
    CREATE TABLE vehicles (
      id INTEGER PRIMARY KEY AUTOINCREMENT, plate TEXT UNIQUE NOT NULL,
      brand TEXT, vtype TEXT, purpose TEXT, photo_path TEXT,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE drivers (
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, surname TEXT NOT NULL,
      notes TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE movements (
      id INTEGER PRIMARY KEY AUTOINCREMENT, movement_number INTEGER UNIQUE,
      vehicle_id INTEGER NOT NULL, driver_id INTEGER NOT NULL, date TEXT NOT NULL,
      start_km INTEGER NOT NULL, end_km INTEGER, route TEXT, purpose TEXT,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE fuel (
      id INTEGER PRIMARY KEY AUTOINCREMENT, vehicle_id INTEGER NOT NULL,
      driver_id INTEGER NOT NULL, date TEXT NOT NULL, liters REAL NOT NULL,
      mileage INTEGER, cost REAL DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE tank (
      id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, liters REAL NOT NULL,
      type TEXT NOT NULL CHECK(type IN ('fill','consume')), notes TEXT,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE pump (
      id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, reading REAL NOT NULL,
      liters_dispensed REAL NOT NULL, vehicle_plate TEXT, driver_name TEXT, notes TEXT,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE purposes (
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL,
      description TEXT, category TEXT DEFAULT 'general', active INTEGER DEFAULT 1,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE system_settings (
      id INTEGER PRIMARY KEY AUTOINCREMENT, setting_name TEXT UNIQUE NOT NULL,
      setting_value TEXT NOT NULL, notes TEXT,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.execute(
        "INSERT INTO vehicles VALUES (7, ?, ?, ?, ?, ?, ?, ?)",
        ("ΚΗΙ 1234", "Ford", "Van", "Καθαριότητα", None,
         "2026-01-02 10:00:00", "2026-01-02 10:00:00"),
    )
    conn.execute(
        "INSERT INTO drivers VALUES (9, ?, ?, ?, ?, ?)",
        ("Γιώργος", "Παπαδόπουλος", None,
         "2026-01-02 10:00:00", "2026-01-02 10:00:00"),
    )
    conn.execute(
        "INSERT INTO movements VALUES (11, 42, 7, 9, ?, 1200, NULL, ?, ?, ?, ?)",
        ("2026-01-03", "Άργος - Κέντρο", "Αποκομιδή",
         "2026-01-03 08:00:00", "2026-01-03 08:00:00"),
    )
    conn.execute(
        "INSERT INTO fuel VALUES (13, 7, 9, ?, ?, 1200, ?, ?)",
        ("2026-01-03", 35.5, 70.25, "2026-01-03 09:00:00"),
    )
    conn.execute(
        "INSERT INTO tank VALUES (15, ?, ?, 'fill', ?, ?)",
        ("2026-01-01", 5000.0, "Αρχικό γέμισμα", "2026-01-01 08:00:00"),
    )
    conn.execute(
        "INSERT INTO pump VALUES (17, ?, ?, ?, ?, ?, ?, ?)",
        ("2026-01-03 09:00:00", 1768817.5, 35.5, "ΚΗΙ 1234",
         "Γιώργος Παπαδόπουλος", None, "2026-01-03 09:00:00"),
    )
    conn.execute(
        "INSERT INTO purposes VALUES (19, ?, ?, ?, 1, ?, ?)",
        ("Αποκομιδή", "Αποκομιδή απορριμμάτων", "operation",
         "2026-01-01 08:00:00", "2026-01-01 08:00:00"),
    )
    conn.execute(
        "INSERT INTO system_settings VALUES (21, ?, ?, ?, ?)",
        ("movement_counter", "45", "Legacy counter",
         "2026-01-03 09:00:00"),
    )
    conn.commit()
    conn.close()


def test_import_sqlite_into_isolated_postgres_schema(tmp_path, monkeypatch):
    database_url = os.environ.get("FLEET_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set FLEET_TEST_DATABASE_URL to run PostgreSQL importer integration test")

    import psycopg
    from psycopg.conninfo import make_conninfo
    from server.import_sqlite import import_data
    from server.movement_numbers import next_movement_number

    schema = "fleet_import_test"
    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        admin.execute(f'CREATE SCHEMA "{schema}"')

    isolated_url = make_conninfo(database_url, options=f"-c search_path={schema}")
    monkeypatch.setenv("FLEET_DATABASE_URL", isolated_url)
    from pathlib import Path
    migration = Path(__file__).parents[1] / "server" / "migrations" / "001_domain_schema.sql"
    with psycopg.connect(isolated_url) as target:
        target.execute(migration.read_text(encoding="utf-8"))
        target.execute("CREATE TABLE app_metadata (key TEXT PRIMARY KEY, value BIGINT NOT NULL)")
        target.execute("INSERT INTO app_metadata(key, value) VALUES (%s, %s)", ("data_version", 1))
    source = tmp_path / "legacy-fleet.db"
    _make_legacy_database(source)

    try:
        counts = import_data(source)
        assert counts == {
            "vehicles": 1, "drivers": 1, "movements": 1, "fuel": 1,
            "tank": 1, "pump": 1, "purposes": 1, "system_settings": 1,
        }
        with psycopg.connect(isolated_url) as target:
            vehicle = target.execute(
                "SELECT id, plate, brand FROM vehicles"
            ).fetchone()
            movement = target.execute(
                "SELECT id, movement_number, end_km FROM movements"
            ).fetchone()
            assert vehicle == (7, "ΚΗΙ 1234", "Ford")
            assert movement == (11, 42, None)
            assert next_movement_number(target) == 46
            next_vehicle_id = target.execute(
                "INSERT INTO vehicles (plate) VALUES ('ΝΕΟ 1') RETURNING id"
            ).fetchone()[0]
            assert next_vehicle_id == 8

        from server import services
        fuel = services.create_extra_record("fuel", {
            "vehicle_id": 7, "driver_id": 9, "date": "2026-01-04",
            "liters": 25.5, "mileage": 1300, "cost": 51.0,
        })
        assert fuel["liters"] == 25.5
        updated = services.update_extra_record("purposes", 19, {"active": 0})
        assert updated["active"] == 0
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
