# Uptime Kuma

Self-hosted HTTP/HTTPS, TLS certificate, and Docker container uptime monitoring exposed at `https://uptime.<domain>`.

## Architecture

- **uptime-kuma** (`louislam/uptime-kuma:2`): Runs behind Traefik (`internal-chain@file`, Tailscale-only). SQLite data lives in the Docker volume `nexus-uptime-kuma-data`; do not move it back to a macOS bind mount (SQLite over virtiofs corrupts).
- Docker container monitors use a Kuma Docker host of type **TCP** at `tcp://socket-proxy:2375`; the raw Docker socket is intentionally not mounted.
- The container also joins `nexus_auth`, `nexus_backrest`, `nexus_teslamate`, and `nexus_transmission` (static `192.168.158.9`) so HTTP monitors can resolve isolated services directly. Transmission's RPC whitelist includes that address.
- Uses `host.docker.internal:9210/health` to monitor HAVM (Home Assistant OS VM).

## Monitor naming and tags

Use a consistent name and tag for paired checks:

- `<Service> (App)` for HTTP/keyword monitors, tagged `App`.
- `<Service> (Container)` for Docker monitors, tagged `Container`.

This lets you filter the dashboard by tag and keeps the two failure modes
visually distinct. Monitor names and tags live in the Kuma SQLite database
(volume `nexus-uptime-kuma-data`), not in this repository.

## Backups

The SQLite database is in the named volume `nexus-uptime-kuma-data`, so it is
**not** covered by Backrest's `${NEXUS_DATA_DIRECTORY}/Config` mount. Back it up
with a volume-aware job (for example a container that runs
`sqlite3 /data/kuma.db ".backup /backup/kuma.db"`), or use Kuma's built-in
export. The pre-migration copy in `${NEXUS_DATA_DIRECTORY}/Config/uptime-kuma`
is a stale, corrupt bind-mount snapshot and should not be restored.

## Secrets (`config/secrets.enc.yml`)

- `uptime_kuma_admin_user` / `uptime_kuma_admin_password`: Admin login credentials.
- `discord_webhook_url`: Synced automatically on deploy via `scripts/sync-monitoring-webhooks.py`.
