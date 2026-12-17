"""Apply versioned SQL migrations in a transaction."""
from pathlib import Path
from .db import connect

MIGRATIONS_DIR = Path(__file__).with_name("migrations")


def apply_migrations():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW())""")
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if conn.execute("SELECT 1 FROM schema_migrations WHERE version=%s", (path.name,)).fetchone():
                continue
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations(version) VALUES (%s)", (path.name,))
            print(f"Applied {path.name}")


if __name__ == "__main__":
    apply_migrations()
