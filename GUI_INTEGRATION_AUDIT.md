# Desktop GUI integration audit

Branch: `multiuser-lan`

## Scope inspected

- `fleet_manager_improved.py` (5,650 lines; latest branch scan)
- `database.py`
- `client/api_client.py`
- `client/sync.py`

The desktop entry point still constructs `DatabaseManager` directly and authenticates against the legacy local password dialog. It is not yet using the LAN API.

## Findings

A refreshed static scan of `fleet_manager_improved.py` on `multiuser-lan` found 128 source lines referencing `self.db` (including direct SQL, database helper calls, initialization and shutdown). This is a line count, not a count of unique SQL statements; conditional local-mode branches remain intentionally present. The scan confirms the GUI is not a drop-in database swap.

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

The API, PostgreSQL schema/migrations, SQLite import utility, HTTP client, sync monitor and their CI coverage exist. The GUI has repository-backed LAN branches for several workflows (vehicles/drivers, movements, fuel/tank/pump, purposes, dashboard and selected reports/analytics), but application startup still constructs the local `DatabaseManager` and uses the legacy local password dialog. The LAN startup guard remains closed. The remaining direct SQLite references include unmigrated screens/reports/settings and local-mode branches; each must be classified before the guard can be changed. No real user database has been imported, and no deployment should be attempted until integration and backup/restore checks are complete.

## Latest static-scan checkpoint

- Branch: `multiuser-lan`
- File: `fleet_manager_improved.py`
- File length: 5,650 lines
- Lines containing `self.db`, `self.db_manager`, `self.conn` or `self.cursor`: 128
- Startup still calls `_setup_database()` and `_authenticate_user()` after the LAN safety gate; the standalone `client/login_dialog.py` is not wired into startup.
- The GUI still uses `DatabaseManager` in local mode, which must remain supported. Therefore the target is not zero `self.db` references; it is zero unguarded local database access in LAN execution paths, verified by tests.
- Do not enable LAN mode based solely on a lower static-reference count. Require workflow-by-workflow classification, role checks, safe sync callbacks and two-client verification.


## Method-level reference inventory (latest scan)

The 128 matching source lines are distributed across methods as follows (counts are matching lines, not necessarily un-migrated LAN operations):

| Method | Matching lines |
|---|---:|
| `_update_statistics` | 16 |
| `_export_excel` | 8 |
| `_add_fuel` | 7 |
| `_show_vehicle_statistics` | 6 |
| `_refill_tank` | 4 |
| `_load_fuel_combos` | 4 |
| `_get_monthly_data` | 4 |
| `_show_vehicle_history` | 4 |
| `_load_movements` | 4 |
| `_refresh_movement_combos` | 4 |

The next review should inspect these methods first, separating their LAN repository branch from their retained local SQLite branch. The remaining one- or two-line references are spread across vehicle/driver CRUD, fuel and pump displays, purpose management, exports, analytics and lifecycle helpers. A reference count alone cannot establish LAN safety: verify that every LAN branch avoids SQLite, propagates API errors, enforces the correct role, and does not overwrite unsaved user input.


## Follow-up review: remaining GUI integration risks

Reviewed again on the current `multiuser-lan` branch after the method-level inventory.

### Confirmed safe LAN/local split in reviewed paths

- Vehicle and driver create/update use `LanFleetRepository` in LAN mode; local SQL remains in the local-mode branch.
- Vehicle/driver deletion is deliberately blocked in LAN mode pending a non-destructive archive policy.
- Fuel entry uses the atomic server transaction in LAN mode; local SQLite transaction remains separate.
- Fuel and movement dropdowns, purpose management, movement creation/closing, vehicle lookup and tank display have explicit repository branches.
- Vehicle photos remain workstation-local and are not written as shared filesystem paths.
- Movement document generation is file-based and runs on the client after the server returns the movement number. This is consistent with the local-document requirement, but needs a two-client test to verify file naming and print/open behavior on both Windows and Linux.

### Remaining items that must not be mistaken for completed LAN integration

1. **Startup/authentication is still local-only.** The current startup path calls `_setup_database()` and `_authenticate_user()`; these instantiate SQLite and show the legacy password dialog. The standalone connection/login dialog is not wired into startup. LAN mode must not be enabled until the startup flow selects a connection profile first, authenticates against the server, injects the API client/repository and role permissions, and guarantees logout/cleanup.
2. **Some UI workflows still contain local SQL or local DatabaseManager calls.** The remaining hotspots include pump history/manual reading, detailed vehicle history/profile queries, monthly/Excel exports, dashboard aggregation, driver analytics, backup and local settings. Each requires a method-by-method LAN branch or an explicit decision that the feature is workstation-local.
3. **Permissions are not yet proven end-to-end.** Repository/server role checks exist, but every mutating GUI action and admin-only control must be checked, including settings and user management. Hiding/disabling a control is not a substitute for server authorization.
4. **Sync is not yet wired to the main window.** Keep the monitor inactive until startup/session lifecycle is integrated. When wired, refresh only list/counter widgets and preserve unsaved form state; stop polling on logout, 401 and window close.
5. **Archive policy remains unresolved.** Do not add LAN delete endpoints for vehicles/drivers or enable the existing delete actions. Existing foreign-key behavior can remove dependent history.
6. **Exports and analytics require parity checks.** Verify date filtering, missing related records, ordering, numeric totals and Greek text/CSV encoding against local-mode outputs before marking each report complete.

### Next implementation order

1. Finish a complete method-level classification of the remaining SQL-backed screens (pump, detailed reports, dashboard, analytics, settings and backup).
2. Implement explicit server-side read/report operations for the remaining shared-data views and wire the corresponding LAN branches; avoid generic client-side SQL.
3. Wire the connection-profile and login flow into startup, then inject repository and permissions before building shared-data screens. Keep local mode unchanged and fail closed if the LAN server is unavailable.
4. Add GUI permission coverage and safe sync lifecycle tests.
5. Run two-client integration tests, including simultaneous movement creation, fuel/tank transactions, refresh behavior, local document generation/printing and server restart handling.
6. Only after these pass, consider opening the LAN startup guard and prepare Windows-server/Linux-client deployment and backup/restore instructions.

### CI checkpoint

The GitHub Actions run for commit `a66b547b63f9dc99eaefb256482c1f67fa8c9832` completed with conclusion `success` (workflow: LAN API tests). This confirms only the checks in that workflow; it does not certify full GUI integration or a real two-client LAN deployment.


## Final static pass before office validation (2026-12-19)

- Re-scanned the complete `fleet_manager_improved.py` (5,650 lines). There are 128 lines containing references to `self.db`, `self.db_manager`, `self.conn` or `self.cursor`. This is a reference count, not a count of unresolved LAN defects: most are in explicit local-mode branches. Each remaining occurrence must be assessed by its containing method and call path before LAN is enabled.
- Confirmed that the startup gate still rejects LAN mode via `gui_mode_supported()`. This is intentional and must remain in place until the login/session lifecycle and every shared-data GUI path are wired and covered.
- Confirmed local backup is blocked in LAN mode with a message that central database backups are a server administrator responsibility; do not generate a misleading client-side SQLite backup of shared data.
- Confirmed the repository already provides LAN aggregation paths for driver analytics, all-driver summaries, monthly vehicle reports, vehicle statistics and fuel history. The GUI has LAN branches for the corresponding views. These paths still require parity tests against known data before release.
- The current GUI retains placeholder methods for system statistics, old-data cleanup and editing completed movements. These are not safe to silently expose as finished functionality; completed-movement editing needs a defined audit/history policy, and cleanup must not delete shared operational history.
- The GitHub Actions run for commit `bf1882ab747b7fcd7ef3496fa9c37893f2e06a24` completed successfully (LAN API tests). This workflow does not exercise the Tkinter GUI or two real workstations.

### Release gate

The software is not yet marked LAN-ready. Before removing the startup gate, complete and test: (a) connection profile/login UI and session injection at startup, (b) role-aware enable/disable behavior for every mutating/admin action, (c) safe refresh/polling lifecycle, (d) explicit server backup/restore procedure, (e) all remaining GUI report/export/settings paths, and (f) automated GUI/repository tests. Then perform the real Windows-server/Linux-client acceptance test at the office. Keep local mode available and unchanged throughout.


## Report/export review (2026-12-22)

Reviewed the current LAN branches for the following desktop workflows:

- Monthly vehicle report: `_get_monthly_data()` returns `LanFleetRepository.monthly_vehicle_report()` in LAN mode. The repository reads all pages of vehicles, movements and fuel through the API and calculates completed movements, kilometres, fuel totals, refills and efficiency.
- System dashboard statistics: `_update_statistics()` reads vehicles, drivers, movements, fuel and tank entries from the repository in LAN mode. No local SQLite query is executed in that branch.
- Vehicle movement history and statistics: `_show_vehicle_history()` and `_show_vehicle_statistics()` use shared repository reads in LAN mode and retain local SQL only in their local-mode branches.
- Vehicle fuel history: `_show_vehicle_fuel_history()` uses the repository's shared fuel history mapping in LAN mode.
- CSV movement/fuel exports: `_export_movements_csv()` and `_export_fuel_csv()` build export rows from API-backed records in LAN mode.
- Excel export: `_export_excel()` builds movement, fuel, vehicle and driver sheets from API-backed records in LAN mode.
- Driver analytics and comparison: the GUI delegates to `driver_analytics()` and `all_drivers_summary()` in the LAN repository.
- Pump history: `_show_pump_history()` uses shared API records in LAN mode; it intentionally displays the latest 50 rows.

The repository already has automated tests for full-page pagination, monthly vehicle aggregation, vehicle statistics, vehicle fuel history, driver analytics and all-driver summaries. The report/export review was a source-level integration review; it is not a GUI runtime test and does not establish parity against a live PostgreSQL dataset.

### Remaining report/export validation

1. Compare generated CSV and Excel contents against a controlled fixture with Greek names, missing optional fields, active movements and multiple pages of records.
2. Run the same fixture through local SQLite and LAN repository paths and compare totals, row ordering and date boundaries.
3. Exercise file creation and opening on Windows and Linux.
4. Keep the LAN startup gate closed until the connection/login/session flow and all other shared-data screens have passed their respective tests.


## Server-side role enforcement review (2026-12-22)

Reviewed the FastAPI route dependencies in `server/main.py`:

- Read endpoints for vehicles, drivers, movements, fuel, tank, pump, purposes and settings use the read-role policy.
- Record creation and updates use the write-role policy, including movement closure, tank/pump operations and purpose changes.
- Fuel transaction creation is a write-role operation and remains a single server-side transaction.
- Updating system settings and all user-management endpoints require the administrator role.
- The standalone fuel-create endpoint intentionally rejects direct creation so callers must use the atomic fuel transaction endpoint.

This confirms server-side role dependencies are present on the reviewed routes. It does not replace endpoint-level authorization tests, nor does it prove every GUI control is appropriately hidden/disabled. The server remains the security boundary; client-side permission checks are only a user-interface safeguard.


## Follow-up verification (2026-12-25)

- The GUI close handler now attempts `_clear_lan_session()` even if an unexpected exception occurs while closing. The cleanup clears in-memory API/permission references first and treats remote logout as best-effort.
- Regression coverage verifies the forced-close cleanup path.
- `tests/test_sync_monitor.py` covers version-change notifications, minimum polling interval, stopping on HTTP 401, offline error reporting with continued polling, and cancellation of a pending callback.
- These tests validate the `SyncMonitor` component in isolation. They do **not** mean it is wired into the main GUI: startup still does not attach a monitor or define a safe refresh callback.
- Latest CI status at this checkpoint: the close-cleanup test workflow passed after correcting the test's AST traversal. The latest sync-monitor test workflow is running; its final result must be checked before treating the added tests as green.
- LAN startup remains intentionally blocked. No live SQLite import, production database operation, or office deployment was performed.

- A further sync lifecycle edge case is now covered: if the initial `/api/v1/sync/version` request returns HTTP 401 before polling begins, `SyncMonitor.start()` stops immediately instead of scheduling repeated requests. The regression test and implementation both passed GitHub Actions.
