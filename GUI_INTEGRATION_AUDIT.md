# Desktop GUI integration audit

Branch: `multiuser-lan`

## Scope inspected

- `fleet_manager_improved.py` (5,238 lines)
- `database.py`
- `client/api_client.py`
- `client/sync.py`

The desktop entry point still constructs `DatabaseManager` directly and authenticates against the legacy local password dialog. It is not yet using the LAN API.

## Findings

A static scan of `fleet_manager_improved.py` found 125 references to `self.db` calls or direct connection/cursor access. This is not a drop-in database swap.

Direct SQL in the GUI covers:

- Vehicle and driver create/update/delete, lookups, photo paths and dropdown data.
- Fuel entry, tank consumption/refill, pump meter updates and history.
- Purpose administration.
- Movement creation, closing a movement, active vehicle checks and movement lists.
- CSV/Excel exports, monthly summaries, dashboard totals and vehicle/driver analytics.
- Backup and local settings.

The GUI also calls specialized `DatabaseManager` methods for movement numbering, pump readings/history, purposes, driver analytics and summaries.

## Integration rules

1. Keep the existing Tkinter screens, widgets, validation, translations and workflows.
2. Keep PDF generation, printer selection, photos, exports and per-client files local.
3. All shared operational records must be read from and written to the central API in LAN mode.
4. A client must never silently fall back to writing shared records into its own SQLite database when the server is unavailable.
5. The 4-second sync callback may refresh data lists and counters, but must not overwrite form fields or unsaved edits.
6. Replace destructive vehicle/driver deletion with an explicit archive/in-use policy before enabling it over the API. The current SQLite foreign keys cascade-delete movement/fuel history, so a naïve DELETE endpoint is unsafe.
7. Reports and analytics must be implemented as explicit API queries/services; do not copy SQL fragments from the Tkinter screen into a generic client-side SQL layer.

## Recommended sequence

1. Add a connection profile and LAN login flow before constructing the main window. Keep local/single-user mode available for existing installations.
2. Introduce a repository boundary for each domain (vehicles, drivers, movements, fuel/tank/pump, purposes/settings).
3. Move mutations first, using API transactions and data-version increments.
4. Move list and lookup reads; then reports/analytics.
5. Attach the sync monitor to safe refresh callbacks and test that unsaved form state survives remote changes.
6. Add end-to-end tests for two clients and verify local PDF/printing still works.

## Current status

The API, PostgreSQL schema/migrations, SQLite import utility, HTTP client, sync monitor and their CI coverage exist. The existing GUI is not yet connected. No real user database has been imported, and no deployment should be attempted until the integration and backup/restore checks are complete.
