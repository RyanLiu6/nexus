# Nexus

Self-hosted homelab for personal services, media streaming, and productivity tools.

## What It Does

- **Dashboard** - Glance YAML dashboard (with private overlay support)
- **Smart Home** - Home Assistant OS with Matter/Thread via HAVM (Apple Silicon Virtualization)
- **Authentication** - Pocket ID (passkey-native OIDC) + Tinyauth (Traefik ForwardAuth) + Headscale
- **Media** - Jellyfin streaming, Transmission downloads
- **Apps** - FoundryVTT (D&D), Sure (finance), Paperless-ngx (documents), BookOrbit (books)
- **Monitoring** - Beszel + Uptime Kuma + Discord alerts
- **Backups** - Automated with Backrest

## Tech Stack

| Component | Technology |
|-----------|------------|
| Runtime | Docker Compose + macOS Virtualization (HAVM) |
| Proxy | Traefik (HTTP→HTTPS redirect, SSL, routing) |
| Auth | Pocket ID (OIDC) + Tinyauth (Traefik ForwardAuth) + Headscale |
| Proxy | Cloudflare DNS |
| Config | PyInfra (generates docker-compose.yml) |
| Secrets | SOPS (planned) / YAML |
| CLI | Python + Invoke |

## Quick Start

```bash
# 1. Clone and bootstrap
git clone <repo-url> ~/dev/nexus && cd ~/dev/nexus
./scripts/bootstrap

# 2. Activate virtual environment
# Option A: Using direnv (recommended) - auto-activates on cd
echo "layout uv" > .envrc && direnv allow
# Option B: Manual activation
source .venv/bin/activate

# 3. Setup and configure secrets
invoke setup
cp config/secrets.sample.yml config/secrets.enc.yml
nano config/secrets.enc.yml   # Add your domain, credentials, and Tailscale users

# 4. Deploy everything
invoke deploy
```

The deploy command handles configuration generation and PyInfra automatically.

> **Tip:** For a complete shell setup with direnv + uv integration, see [here](https://github.com/RyanLiu6/dotfiles).

## Invoke Commands

```bash
invoke --list                    # Show all tasks

invoke deploy --preset home      # Deploy services
invoke up / down / restart       # Container lifecycle
invoke logs --service traefik    # View logs

invoke lint                      # Run linters
invoke test                      # Run tests

invoke health --domain example.com
invoke ops --daily               # Daily maintenance
```

## Services

**Core:** traefik, headscale, ddns, beszel, uptime-kuma, homeassistant, scrypted, fregata
**Auth & Dashboard:** pocket-id, tinyauth, glance
**Media:** jellyfin, transmission
**Apps:** bookorbit, teslamate *(optional: foundryvtt, sure, paperless)*
**Utils:** backups

## Access Control

| Group | Access | Auth |
|-------|--------|------|
| admins | All services + Glance dashboard | Pocket ID Passkey (OIDC + Tinyauth ForwardAuth) |
| members | Shared apps (Headscale, BookOrbit, HA, Jellyfin) | Pocket ID Passkey (OIDC) / App Auth |

## Documentation

| Doc | Contents |
|-----|----------|
| [Authentik Setup Guide](docs/SETUP.md) | How to configure Authentik OIDC property mappings for Headscale |
| [Deployment](docs/DEPLOYMENT.md) | Step-by-step setup guide, invoke tasks, maintenance |
| [Architecture](docs/ARCHITECTURE.md) | Features, tech stack, deployment flow, monitoring & alerting |
| [Access Control](docs/ACCESS_CONTROL.md) | Tailscale ACLs, Authentik, Header Auth |
| [Home Assistant OS](docs/haos-havm-setup.md) | HAOS on Apple Silicon (HAVM), Matter/Thread, and Prometheus |

Each service also has its own README in `services/<name>/README.md`.

## Project Structure

```
nexus/
├── config/             # secrets.enc.yml and preset definitions
├── docs/               # Documentation
├── infra.py            # PyInfra deployment script
├── scripts/            # Bootstrap script
├── services/           # Service definitions (Docker Compose & HAVM)
├── src/nexus/          # Python library
├── templates/          # Jinja templates for configuration generation
├── tasks.py            # Invoke tasks
└── pyproject.toml      # Python config
```

## License

MIT
