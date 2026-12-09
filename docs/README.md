# Nexus Documentation

## Quick Start

1. **[Deployment Guide](DEPLOYMENT.md)** - Follow steps 1-8 to deploy

## Reference

- **[Architecture](ARCHITECTURE.md)** - System design and tech stack
- **[Access Control](ACCESS_CONTROL.md)** - Tailscale, SSH
- **[Home Assistant OS (HAVM)](haos-havm-setup.md)** - Virtualizing HAOS on Apple Silicon alongside Nexus
- **[Home Assistant Night Alarm (Alarmo)](homeassistant-alarmo.md)** - Pointer to the private alarm runbook
- **[Asus Router Setup](ASUS_MERLIN_TAILMON.md)** - Installing Tailscale (Tailmon) and Subnet Routing on Asus Merlin

## Service Documentation

Each service has its own README in `services/<name>/README.md`:

| Service | Purpose |
|---------|---------|
| traefik | Reverse proxy |
| pocket-id | OIDC identity provider |
| tinyauth | Forward-auth gateway |
| glance | Dashboard |
| beszel | Host & Docker container monitoring |
| uptime-kuma | Uptime & TLS certificate monitoring |
| homeassistant | Home automation platform (HAVM) |
| backups | Automated backups (Backrest) |
| sure | Finance tracking |
| jellyfin | Media server |
| virtue | Media server (secondary Jellyfin) |
| transmission | BitTorrent client |
| bookorbit | Book library |
| foundryvtt | Virtual tabletop (public) |
| teslamate | Tesla data logging |
| paperless | Optional document management |
| scrypted | HomeKit/Home Assistant camera bridge |

## Troubleshooting

Check service READMEs in `services/<name>/README.md` for troubleshooting guides.
