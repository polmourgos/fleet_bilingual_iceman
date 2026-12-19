# LAN deployment and office acceptance checklist

Target topology:
- Windows workstation: central Fleet API + PostgreSQL server, and optionally a desktop client.
- Linux workstation: desktop client.
- Both clients use the same central API/database for shared fleet records.
- PDFs, printing jobs, vehicle photos and other workstation files remain local to the workstation that creates them.

## Before installing at the office

- [ ] Confirm the branch is `multiuser-lan`; do not merge into `main` yet.
- [ ] Keep the original `polmourgos/fleet_manager` repository untouched.
- [ ] Decide whether the repository's tracked `fleet.db` contains municipal/personal data. Do not publish or migrate it until the privacy decision is made.
- [ ] Prepare a full backup of the existing live SQLite database and verify that the backup can be opened.
- [ ] Install PostgreSQL on the Windows server and create a dedicated database and least-privilege application role.
- [ ] Configure `FLEET_DATABASE_URL` and a strong `FLEET_JWT_SECRET` (at least 32 characters) outside source control.
- [ ] Run server migrations and create the first administrator account.
- [ ] Restrict the API port to the trusted office LAN/firewall. Do not expose it directly to the public internet.
- [ ] Use HTTPS if traffic can leave a trusted isolated LAN.
- [ ] Import a copy of the SQLite database first, never the only live copy. Confirm counts and integrity before any production import.
- [ ] Confirm the LAN desktop startup/login gate has been deliberately enabled only after all release gates in `GUI_INTEGRATION_AUDIT.md` pass.

## Acceptance tests with both workstations

- [ ] Windows client logs in as administrator and can manage users.
- [ ] Linux client logs in as operator and can create/update permitted records.
- [ ] Viewer account can read but cannot create, update or change settings.
- [ ] Create movements simultaneously from both clients; movement numbers must be unique.
- [ ] Open a movement on one client and verify the other client refreshes shared lists without overwriting unsaved form input.
- [ ] Close a movement and verify both clients show the same end kilometres.
- [ ] Enter fuel from both clients in quick succession; tank balance and pump counter must remain consistent.
- [ ] Verify insufficient tank balance requires explicit confirmation and cannot create partial records.
- [ ] Verify vehicle/driver deletion remains blocked until a safe archive policy is implemented.
- [ ] Verify reports, CSV and Excel exports agree between clients and include Greek characters correctly.
- [ ] Generate a movement document on each workstation; confirm files are saved locally and open/print correctly on Windows and Linux.
- [ ] Add a vehicle photo on each workstation; confirm photo files and paths remain workstation-local.
- [ ] Stop/restart the server and verify clients show a clear connection error without silently switching to local SQLite.
- [ ] Deactivate a test user and verify its next authenticated request is rejected.
- [ ] Close the GUI and verify sync polling stops and the in-memory token is cleared.

## Backup and recovery

- [ ] Schedule PostgreSQL backups on the Windows server.
- [ ] Store backups outside the application/repository folder and restrict access.
- [ ] Test restoring a backup to a separate test database.
- [ ] Document who is responsible for backups and how often they are checked.
- [ ] Keep a separate copy of workstation-local photos and generated documents where required.

## Go-live rule

Do not treat green GitHub Actions results as proof of LAN readiness. Go-live requires the office acceptance tests above, a verified database backup/restore, and confirmation that no shared-data screen silently uses local SQLite.
