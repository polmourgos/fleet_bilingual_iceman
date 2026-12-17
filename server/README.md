# Fleet Manager LAN Server

This is the first, isolated server foundation for the LAN multi-user edition. The existing Tkinter/SQLite application remains unchanged and is still the reference implementation.

## Current scope
- FastAPI service bound to a configurable LAN interface.
- PostgreSQL connection using environment variables.
- Argon2 password hashing and signed access tokens.
- Authenticated change-version endpoint for client polling.
- Health endpoint that does not expose database credentials.
- No production data, passwords, tokens, or database files belong in this repository.

## Not yet implemented
The existing SQLite domain schema and every CRUD operation have **not** been migrated yet. Do not point the current desktop application at this service or use it for real fleet records. The next phase must migrate and validate the domain tables (vehicles, drivers, movements, fuel, tank, pump, purposes, system_settings), then connect the GUI through an API adapter.

## Setup
1. Install PostgreSQL on the Windows server and create an empty database and a dedicated least-privilege application role.
2. Copy `.env.example` to `.env` and set unique secrets/passwords.
3. Install dependencies from `requirements-server.txt`.
4. Run `python -m server.init_db` once to create only the server-authentication and synchronization metadata tables.
5. Create the first user with `python -m server.create_user`.
6. Start with `uvicorn server.main:app --host 0.0.0.0 --port 8000`.

Restrict TCP/8000 to the trusted LAN in Windows Firewall. Do not expose this service to the internet. Use a reserved LAN IP for the Windows server. Configure PostgreSQL so it is reachable only from localhost and the application connects locally.

## Polling
Clients can poll `GET /api/v1/sync/version` every 3–5 seconds. The endpoint returns a monotonically increasing version. The UI should refresh only affected views when the version changes, and must never overwrite unsaved form input.

## Safety
This is a development foundation, not a production-ready deployment. Before go-live, add domain CRUD endpoints, role/permission policy, audit logging, migration/import tooling with row-count and checksum validation, automated backups and restore tests, and integration tests for concurrent movement numbering.
