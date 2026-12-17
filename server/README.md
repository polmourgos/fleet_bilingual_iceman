# Fleet Manager LAN Server

This is the first, isolated server foundation for the LAN multi-user edition. The existing Tkinter/SQLite application remains unchanged and is still the reference implementation.

## Current scope
- FastAPI service, PostgreSQL connection, Argon2 password hashing and JWT login.
- Authenticated change-version endpoint for client polling.
- Versioned PostgreSQL domain schema migration and concurrency-safe movement number sequence.
- No production data, passwords, tokens, or database files belong in this repository.

## Setup
1. Install PostgreSQL on the Windows server and create an empty database and a dedicated least-privilege application role.
2. Copy `.env.example` to `.env` and set unique secrets/passwords.
3. Install dependencies from `requirements-server.txt`.
4. Run `python -m server.init_db` to create authentication and synchronization metadata.
5. Run `python -m server.migrations` to apply the fleet-domain schema.
6. After backing up the SQLite database and confirming the PostgreSQL domain tables are empty, run `python -m server.import_sqlite --source path/to/fleet.db --confirm-empty`. The importer opens SQLite read-only and verifies row counts and SHA-256 digests before committing.
7. Create the first user with `python -m server.create_user`.
8. Start with `uvicorn server.main:app --host 0.0.0.0 --port 8000`.

Restrict TCP/8000 to the trusted LAN in Windows Firewall. Do not expose this service to the internet. Use a reserved LAN IP for the Windows server. Configure PostgreSQL so it is reachable only from localhost and the application connects locally.

## Important migration warning
The SQL migration creates the domain schema. The guarded SQLite importer is available, but has not been run against the user's live database or tested against a provisioned PostgreSQL server. Make a separate backup first and verify the import report. The GUI is not yet connected to this API.

## Polling
Clients can poll `GET /api/v1/sync/version` every 3–5 seconds. Each successful data mutation must increment the version in the same transaction. The UI must refresh only affected views and never overwrite unsaved form input.

This is a development foundation, not a production-ready deployment. Domain CRUD endpoints, permissions, audit logging, import tooling, backups/restore tests and concurrency integration tests remain before go-live.
