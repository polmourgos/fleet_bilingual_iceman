# Fleet Manager LAN Server

The LAN edition is being built in an isolated branch. The existing Tkinter/SQLite application and the repository's default branch remain unchanged.

## Implemented API foundation
- FastAPI, PostgreSQL connection, Argon2 password hashing and JWT login.
- Authenticated change-version endpoint.
- PostgreSQL domain schema migration and concurrency-safe movement number sequence.
- Read endpoints for vehicles, drivers and movements.
- Create/update endpoints for vehicles, drivers, movements, fuel, tank entries and purposes; create endpoint for pump records; update endpoint for system settings.
- Role enforcement: admin and operator can read/write; viewer is read-only.
- Pydantic input validation, parameterized SQL values and transactional data-version increments for all implemented domain writes.
- The SQLite importer remains guarded and has not been run against the live database.

## Setup
1. Install PostgreSQL on the Windows server and create an empty database and a dedicated least-privilege application role.
2. Copy `.env.example` to `.env` and set unique secrets/passwords.
3. Install dependencies from `requirements-server.txt`.
4. Run `python -m server.init_db` to create authentication and synchronization metadata.
5. Run `python -m server.migrations` to apply the fleet-domain schema.
6. Only after a separate SQLite backup and a verified empty PostgreSQL target, consider running the guarded importer.
7. Create users with `python -m server.create_user`.
8. Start with `uvicorn server.main:app --host 0.0.0.0 --port 8000`.

Restrict TCP/8000 to the trusted LAN in Windows Firewall. Do not expose this service to the internet. Configure PostgreSQL to accept application connections locally only.

## API permissions
- `admin`: read and write.
- `operator`: read and write.
- `viewer`: read only.
- Central system-setting updates are restricted to `admin`; operators cannot change server-wide settings.
- Every domain endpoint requires a valid bearer token.
- Deletes are intentionally not exposed yet: the current schema has cascading foreign keys, so a generic delete could erase related movements or fuel records.
- Movement numbers come from a PostgreSQL sequence. If a transaction fails after obtaining a number, a gap may remain; numbers are never reused.

## Synchronization
Every successful create/update increments `app_metadata.data_version` in the same database transaction as the data change. Clients can poll `GET /api/v1/sync/version` every 3–5 seconds. The future desktop adapter must refresh affected views only and never overwrite unsaved form input.

## Not yet production-ready
No live PostgreSQL integration test or import has been performed. The API tests still need to be run against a provisioned test database. The Tkinter GUI is not connected yet. Authentication rate limiting, audit logging, backups/restore tests, deployment as a Windows service, and end-to-end concurrency tests remain before go-live.


## Administrator user management API
- `GET /api/v1/admin/users`: list usernames, roles, active state and creation date. Password hashes are never returned.
- `POST /api/v1/admin/users`: create an account with a password of at least 12 characters and one of the roles `admin`, `operator` or `viewer`.
- `PATCH /api/v1/admin/users/{id}`: update role, active state or reset password.
- All three endpoints require the `admin` role. Passwords are hashed with Argon2 before storage.
- The API serializes administrator changes and prevents deactivating/demoting the last active administrator. An administrator also cannot change their own role or deactivate their own account.
- The desktop API client has corresponding methods. A dedicated user-management screen is not yet connected to the Tkinter GUI.
