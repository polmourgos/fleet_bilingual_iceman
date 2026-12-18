# LAN multi-user implementation plan

## Agreed operating model
- One Windows PC is the always-on LAN server and may also run a desktop client.
- Two desktop users connect over the local network.
- The existing Tkinter interface and local PDF/printing workflow are retained.
- Clients automatically poll for changes; target interval is 3–5 seconds.
- The original `polmourgos/fleet_manager` repository is out of scope and must remain untouched.

## Existing application facts
The current bilingual repository uses SQLite through `database.py` and `DB_PATH = "fleet.db"`. The domain schema currently includes vehicles, drivers, movements, fuel, tank, pump, purposes and system_settings. The GUI is a Tkinter application with tab modules. The current requirements do not include FastAPI or PostgreSQL. Therefore this branch introduces a separate API service rather than replacing the desktop database code in-place.

## Phases
1. **Server foundation (this commit):** isolated FastAPI service, PostgreSQL connection configuration, user table bootstrap, Argon2 password hashing, JWT login, authenticated data-version polling, basic security tests.
2. **Domain schema:** PostgreSQL migrations for all existing tables, preserving IDs, constraints, relationships and indexes. Add a transactional movement-number allocator that is safe under concurrent requests.
3. **API and service layer:** implement CRUD/report endpoints and validation for every existing operation. Increment data_version in the same transaction as each successful mutation.
4. **SQLite import utility:** read-only source access, explicit mapping, preserve IDs and movement numbers, compare table counts and deterministic row digests; never upload the user's live database.
5. **Desktop API adapter:** retain the current GUI; replace database calls behind a repository/service boundary incrementally. Preserve local PDF generation and printer selection.
6. **Automatic refresh:** poll version every 3–5 seconds; refresh affected lists only when version changes, without overwriting active form fields or unsaved edits.
7. **Verification and deployment:** concurrency/integration tests, backup/restore drills, Windows startup service, reserved LAN address, firewall scope, logs and documented rollback.

## Important constraints
- Do not use SQLite over a network share.
- Do not run real records until domain migration, import validation, permissions and backups are complete.
- Do not commit `.env`, passwords, tokens, database dumps or personal records.
- The current `fleet.db` tracked in the upstream repository needs a separate privacy review. This branch does not delete or rewrite it; removing it from a later commit would not erase earlier Git history.
- The existing GUI is not yet connected to this API.


## GUI migration safety gate (current)
- The desktop startup now reads the saved connection profile before opening SQLite.
- Local mode follows the existing startup path unchanged.
- LAN mode is deliberately blocked with a clear warning until all GUI screens have migrated to the API repository. This prevents the dangerous case where a user expects shared data but the program silently opens a local SQLite database.
- This is a safety gate, not LAN GUI support. The next phase is to migrate a complete screen end-to-end (including lookups, writes, permissions and refresh) before enabling LAN mode.


## First GUI repository-backed paths (in progress)
- Vehicle and driver list loading now has a repository-backed branch while preserving the original SQLite branch for local mode.
- Vehicle and driver create/update handlers can call the LAN repository and check write permission when a LAN session is attached.
- Movement dropdown lookups can use server IDs; vehicle/driver ID resolution and active-movement checks have repository-backed paths.
- Vehicle/driver deletion remains deliberately disabled in LAN mode pending a safe archive policy.
- Vehicle photo files stay on each workstation. LAN mode stores no workstation filesystem path in PostgreSQL; a local images/vehicle_photos.json index maps each workstation's own photo files by vehicle plate.
- The LAN startup gate remains closed. Other tabs, reports, analytics, fuel/tank/pump operations and the full session/login lifecycle still contain direct SQLite dependencies and must be migrated and tested before LAN mode can be enabled.
- These branches are preparatory integration code; they do not mean the desktop app can currently run in LAN mode.


## Movement repository adapter
- Added a repository method that joins movement records to vehicle and driver records using server IDs and prepares active and same-day completed rows for the existing movement lists.
- The adapter fails visibly if a movement references a missing vehicle or driver rather than silently hiding inconsistent data.
- Repository tests cover active/completed row mapping and missing references.
- The existing Tkinter movement screen is not yet fully switched to this adapter; keep LAN startup blocked until the GUI integration and tests are completed.


## Movement screen integration progress
- Movement list loading now has a LAN repository path while preserving the original SQLite path for local mode.
- New movements can be created through the API; the PostgreSQL sequence assigns the unique movement number centrally.
- Closing an active movement in LAN mode updates by the stable server record ID stored in the Treeview tag, not by its formatted display number.
- Purpose dropdown loading and last-known vehicle mileage lookup now have repository-backed paths.
- The movement PDF/document generation remains a local workstation operation.
- These changes are preparatory only: startup is still blocked in LAN mode, and the complete GUI has not yet been run against a live server or two clients.


## Tank screen LAN integration progress
- Tank refill entries are now created through the central LAN repository, with the original SQLite path preserved for local mode.
- Tank history is loaded from shared PostgreSQL records in LAN mode.
- Tank level and available-capacity calculations use the full paginated shared tank history; no local SQLite read is used on these migrated paths.
- The tank screen remains preparatory: LAN startup stays blocked until fuel/pump workflows, remaining screens, reports, authentication lifecycle, sync callbacks and two-client verification are complete.

## Fuel and pump screen LAN integration progress
- Fuel list and vehicle/driver dropdowns now read the central shared records in LAN mode.
- Fuel entry uses one dedicated API transaction that inserts the vehicle fuel record and matching tank consumption together.
- The server serializes tank-balance mutations and validates the balance again at commit time; an authorized user may confirm an insufficient balance, matching the existing local workflow.
- Optional pump readings update the shared pump history and current counter in the same transaction only when the meter delta matches the fuel amount within the legacy 1-litre tolerance.
- Manual pump-counter updates use a row-locked server operation; pump history and current counter display are shared across clients.
- Local SQLite behavior remains unchanged. LAN startup remains blocked pending migration of remaining screens, reports, auth/session lifecycle, sync integration and two-client verification.

## Purpose management LAN integration progress
- Purpose listing now reads shared server records and preserves the existing category, text-search and active/inactive filters.
- Adding, editing, deactivating and restoring purposes now use authenticated repository operations in LAN mode; local SQLite behavior is unchanged.
- Purpose dropdowns in the movement and vehicle screens refresh from active shared purposes.
- LAN startup remains blocked pending the remaining settings, reporting/analytics and application lifecycle migrations.

## Reporting and dashboard LAN integration progress
- Movement and fuel CSV exports now assemble their joined rows from the shared API records in LAN mode; local SQLite exports remain unchanged.
- Monthly vehicle report calculations now use central vehicle, movement and fuel records in LAN mode, preserving the existing completed-movement and date filters.
- Dashboard statistics now calculate fleet totals, current-month movements/kilometres/fuel, active movements, tank balance and top five vehicles from shared records in LAN mode.
- The full multi-sheet Excel export now also reads shared movements, fuel, vehicles and drivers in LAN mode. Other detailed vehicle/driver reports and analytics paths remain. LAN startup remains blocked.

## Detailed vehicle and driver reports LAN integration progress
- Vehicle movement history and completed-movement summary now use shared movement, vehicle and driver records in LAN mode.
- Vehicle fuel history and fuel totals/costs now use shared fuel and driver records.
- Vehicle profile statistics now calculate completed movements, kilometres, average distance, odometer range and active movements from shared records.
- Driver analytics and all-driver comparison now calculate from shared movements, fuel, vehicles and drivers while retaining the legacy metric definitions and date filters.
- Analytics adapters fail visibly when related vehicle records are missing. Vehicle photos are resolved from each workstation's local photo index rather than a server filesystem path. LAN startup remains blocked pending remaining screens, lifecycle, sync and end-to-end verification.

## Server-authoritative tank capacity protection
- Central tank refill creation and tank-history edits now take the same exclusive transaction lock used by fuel consumption.
- The server independently checks the configured 10,000-litre tank capacity before accepting a refill or a change that increases the effective fill balance; over-capacity writes return HTTP 409.
- The desktop's capacity check remains a convenience only; the server check is authoritative against concurrent clients.

## LAN startup preparation and safety checks
- The vehicle form's initial purpose dropdown now loads from the shared repository in LAN mode; it no longer assumes a local DatabaseManager during UI construction.
- The local SQLite backup command now explicitly refuses to run in LAN mode and explains that a central database backup must be performed on the server. This avoids dereferencing a nonexistent local database or creating a misleading workstation-only backup.
- These are safety fixes only; LAN startup remains deliberately blocked until all remaining direct database paths, user permissions, session lifecycle and sync refresh behavior are verified.

## LAN session lifecycle hardening
- The API client now clears its in-memory JWT, username and role immediately when the server returns HTTP 401, preventing reuse of expired or rejected sessions.
- The sync monitor now stops polling after a 401 response instead of repeatedly querying with an invalid token; the error callback is notified once.
- Unit tests cover both client-side session invalidation and monitor shutdown. Full GUI login/logout wiring and a user-facing re-authentication flow remain pending.

## Server-side settings permission correction
- Central system settings remain readable by authenticated roles, but updates now require the `admin` role specifically; `operator` can no longer modify server-wide settings.
- Added focused tests for the server role dependency: admin-only access, rejection of operator/viewer, and continued operator access to ordinary record writes.

## Reusable desktop connection/login dialog (preparation)
- Added `client/login_dialog.py`, a standalone Tkinter dialog with local SQLite and central LAN choices.
- LAN selection requires a server origin, username and password; it checks server availability and authenticates through the existing API client.
- Passwords are cleared from the dialog after success or cancellation; the connection profile stores only the mode and server URL.
- A failed LAN connection is shown as an error and never falls back to local SQLite.
- Added unit tests for local selection, successful LAN authentication, failed-server behavior and invalid modes.
- This is a reusable UI component, not yet wired into application startup. The existing LAN startup safety gate remains closed until the remaining GUI screens and session lifecycle are migrated and verified.


## Administrator user management API (implementation in progress)
- Added administrator-only endpoints to list, create and update application users.
- Returned user records exclude password hashes; passwords are Argon2-hashed and require at least 12 characters.
- Supports the existing roles `admin`, `operator` and `viewer`, account activation/deactivation and password reset.
- Database table locking serializes role/activation changes; the API prevents removal of the last active administrator and prevents an administrator from demoting or deactivating their own account.
- Added strict request validation tests and API-client methods. The Tkinter user-management screen and full database-backed endpoint tests remain to be completed.


## Tkinter administrator user management screen (new)
- Added a standalone modal dialog for administrators to list central users, create accounts, change roles, activate/deactivate accounts and reset passwords.
- The dialog checks the local role helper before opening; the API independently enforces administrator authorization and its last-admin/self-lockout safeguards.
- Passwords are entered as masked fields and sent only to the API; they are not saved in the desktop connection profile.
- Added tests for PATCH payload validation. The dialog is not yet linked to the main application's startup/session lifecycle; LAN mode remains blocked until the remaining integration and end-to-end checks are complete.


## Main-window integration hooks for administrator user management
- Added a disabled-by-default Tools menu entry for central user management.
- Added a guarded handler that opens the existing administrator dialog only when an authenticated API session is present and the current role is admin.
- Added LAN session attach/clear hooks. The attach hook currently rejects LAN sessions while `gui_mode_supported()` remains false, so it cannot mix a central account session with the still-local SQLite data screens.
- Application shutdown clears any in-memory API token and stops a sync monitor before closing the local database.
- The menu remains disabled in the current local-only startup. This is intentional; full LAN login and activation must wait until the GUI data screens are migrated together.

## Additional vehicle report migration
- Added repository methods for vehicle profile statistics and fuel history, including server-ID joins to driver names, chronological ordering and explicit missing-reference errors.
- The existing Tkinter vehicle statistics and fuel-history windows now use those repository methods in LAN mode; local SQLite behavior remains unchanged.
- Added unit tests for completed/active movement statistics, vehicle profile data, fuel history ordering and missing driver references.
- This is another migrated report path, not LAN readiness. The static audit still finds many direct SQLite reads/writes in other GUI workflows; startup must remain blocked until they are all accounted for and tested.

## Monthly vehicle report migration
- Moved the LAN monthly vehicle aggregation into `LanFleetRepository.monthly_vehicle_report()` so the GUI no longer duplicates shared-record joins and calculations.
- Added tests for date boundaries, completed versus active movements, vehicles without activity, fuel totals, average refill size and km/L efficiency.
- The GUI now delegates its LAN monthly report data to the tested repository adapter; the local SQLite report path remains unchanged.
