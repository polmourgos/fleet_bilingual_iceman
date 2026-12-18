# LAN connection profile

Branch: `multiuser-lan`

## Current implementation

- `client/connection.py` defines a validated connection profile with two modes:
  - `local`: existing single-computer SQLite mode.
  - `lan`: a central Fleet API URL.
- Only mode and server URL are suitable for persistence in `user_settings.json`.
- Usernames, passwords and JWT access tokens are not stored in the profile.
- `authenticate_lan()` checks `/health` before login and returns an authenticated in-memory API client.
- A failed LAN health check or login raises an error. It never switches to local SQLite automatically.
- Server URLs must be HTTP(S) origins without embedded credentials, query strings, fragments or API paths.

## Security note

Plain HTTP sends login credentials and API traffic without transport encryption. It should only be used on a trusted, isolated LAN. For untrusted networks, configure HTTPS at the server/reverse proxy and use an HTTPS URL. Do not expose the API port directly to the public internet.

## Not yet integrated into the desktop startup

The current GUI still initializes `DatabaseManager` before its legacy local password dialog. This profile module is a tested building block, not an enabled multi-user mode. Do not select LAN mode in production or import live data until the complete GUI repository migration, startup/login dialog, role-aware UI, synchronization callbacks, backup/restore and two-client tests are complete.

The original `polmourgos/fleet_manager` repository and the `main` branch are outside this work.
