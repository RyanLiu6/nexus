# Nexus Documentation

## Quick Start

1. **[Deployment Guide](DEPLOYMENT.md)** - Follow steps 1-8 to deploy

## Reference

- **[Architecture](ARCHITECTURE.md)** - System design and tech stack
- **[Access Control](ACCESS_CONTROL.md)** - Tailscale, SSH
- **[DNS Filtering](DNS_FILTERING.md)** - Ad-blocking and malware protection via Cloudflare Gateway
- **[Home Assistant OS (HAVM)](haos-havm-setup.md)** - Virtualizing HAOS on Apple Silicon alongside Nexus
- **[Home Assistant Night Alarm (Alarmo)](homeassistant-alarmo.md)** - Nightly Alarmo setup, monitored sensors, Discord logging, and Alarm dashboard tab
- **[Asus Router Setup](ASUS_MERLIN_TAILMON.md)** - Installing Tailscale (Tailmon) and Subnet Routing on Asus Merlin

## Service Documentation

Each service has its own README in `services/<name>/README.md`:

| Service | Purpose |
|---------|---------|
| traefik | Reverse proxy |
| beszel | Host & Docker container monitoring |
| uptime-kuma | Uptime & TLS certificate monitoring |
| homeassistant | Home automation platform (HAVM) |
| backups | Automated backups (Backrest) |
| sure | Finance tracking |
| jellyfin | Media server |
| virtue | Media server (secondary Jellyfin) |
| transmission | BitTorrent client |
| paperless | Document management |
| bookorbit | Book library |
| foundryvtt | Virtual tabletop (public) |

## Troubleshooting

Check service READMEs in `services/<name>/README.md` for troubleshooting guides.
