# Transmission <img src="https://upload.wikimedia.org/wikipedia/commons/6/6d/Transmission_icon.png" width="24">

[Transmission](https://transmissionbt.com/) is a BitTorrent client running in the
LinuxServer image behind Gluetun/ProtonVPN.

## Deployment

Transmission is part of the `home` preset:

```bash
invoke deploy --preset home
```

- **Network:** `network_mode: service:gluetun`; Gluetun joins only the isolated
  `nexus_transmission` bridge, which Traefik also joins.
- **Config:** `${NEXUS_DATA_DIRECTORY}/Config/transmission/settings.json`
- **RPC:** port `9091`, internal only. The UI is routed by Traefik and protected
  by `tinyauth-chain@file`.
- **Peer port:** forwarded by Gluetun/ProtonVPN; do not publish `51413` manually.

## Security

| Control | Value |
|---------|-------|
| RPC password | none (accepted risk) |
| RPC IP whitelist | `127.0.0.1` plus Traefik's and Uptime Kuma's static IPs on `nexus_transmission` |
| RPC host whitelist | `transmission.<domain>,localhost,127.0.0.1` |
| Network reachability | only Traefik and Uptime Kuma join `nexus_transmission` |
| UI authentication | Traefik `tinyauth-chain@file` |

The LinuxServer init script applies `WHITELIST` and `HOST_WHITELIST` from
`services/transmission/docker-compose.yml` on every container start. Keep
`127.0.0.1` in both lists so the container healthcheck and Gluetun port-forward
hook continue to work.

Accepted risk: because RPC has no password, a compromise of Traefik or Gluetun
still exposes Transmission RPC. The whitelist and network isolation are the
only controls.

## Backups

Transmission config lives under `Config/transmission` and is included in the
Backrest daily snapshot. Downloaded media under `Media` is not backed up by
Backrest; back that up separately if needed.

---

## Troubleshooting

### Web UI not accessible

1. Check Traefik labels and the `nexus_transmission` network.
2. Verify the container: `docker ps | grep transmission`.
3. Check `docker logs transmission`.
4. Confirm the request Host header matches the whitelist.

### Can't download

1. Check Gluetun/ProtonVPN port forwarding.
2. Verify the download directory exists and has free space.
3. Check the tracker status.

### Slow downloads

1. Check ISP throttling.
2. Verify the forwarded peer port.
3. Increase peer connections or pick a healthier torrent.

---

## Useful commands

```bash
docker logs transmission -f
docker restart transmission
docker exec transmission transmission-remote -l
docker exec transmission transmission-remote -a "magnet:?xt=..."
docker exec transmission transmission-remote -t all -r
```

## Ports

| Port | Purpose |
|------|---------|
| 9091 | RPC/Web UI (internal only; reached through Traefik) |
| 51413 | Peer traffic (forwarded by Gluetun) |
