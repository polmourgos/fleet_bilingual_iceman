"""Initialize only server metadata tables; does not alter fleet-domain tables."""
from .db import connect

DDL = """
CREATE TABLE IF NOT EXISTS app_users (
    id BIGSERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'operator' CHECK (role IN ('admin', 'operator', 'viewer')),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS app_metadata (
    key TEXT PRIMARY KEY,
    value BIGINT NOT NULL
);
INSERT INTO app_metadata(key, value) VALUES ('data_version', 1)
ON CONFLICT (key) DO NOTHING;
"""


def main():
    with connect() as conn:
        conn.execute(DDL)
    print("Server metadata tables are ready. Fleet-domain tables were not modified.")


if __name__ == "__main__":
    main()
