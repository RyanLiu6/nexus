# Access Control

## Overview

Nexus uses a **Tailscale-first security model** with role-based access control.

| Layer | Purpose | Configuration |
|-------|---------|---------------|
| **Headscale ACLs** | Network access (who can reach server) | `tailscale/acl.hujson` |
| **Traefik + Tinyauth** | ForwardAuth for admin-only apps | `services/tinyauth/docker-compose.yml` |
| **Pocket ID** | OIDC identity provider (passkeys) | `services/pocket-id/` |

## Access Levels

| Group | Services | SSH |
|-------|----------|-----|
| `admins` | All services | Yes |
| `members` | Virtue, Jellyfin, Home Assistant, BookOrbit, Headscale, FoundryVTT | No |

## Architecture

```text
Internet / Tailscale clients
        │
        ▼
Headscale ACLs (network-level reachability)
        │
        ▼
Traefik (tailscale-only + security-headers)
        │
        ├── tinyauth-chain ──► Tinyauth ──► Pocket ID OIDC
        │        (admin-only apps + Virtue for members)
        │
        └── internal-chain ──► app's own auth
                 (Pocket ID OIDC, Home Assistant, Jellyfin, …)
```

---

## Quick Setup

### 1. Configure Users in `secrets.enc.yml`

Edit `config/secrets.enc.yml` (the **single source of truth**):

```yaml
tailscale_users:
  admins:
    - your-email@gmail.com
  members:
    - friend1@gmail.com
```

### 2. Local Headscale Control Server

Headscale runs locally as a container dependency (replaces commercial Tailnet and OAuth credentials).
ACL policies are automatically rendered to `tailscale/acl.hujson` and loaded by Headscale.

### 3. Deploy

```bash
invoke deploy --preset home
```

### 4. Connect Your Server to Headscale (one-time)

```bash
sudo tailscale up --login-server https://headscale.<your-domain> --advertise-tags=tag:nexus-server --ssh
```

> `--ssh` is required — SSH is authenticated by **Tailscale SSH** (tailnet
> identity + the ACL `ssh` block), not the host `sshd`. See
> [SSH Access](#ssh-access) for details and troubleshooting.

---

## Service Access Matrix

`tinyauth-chain` = `tailscale-only + tinyauth + security-headers`.
`internal-chain` = `tailscale-only + security-headers`.

| Service | Tinyauth chain | Own auth | Internet | admins | members |
|---------|----------------|----------|----------|--------|---------|
| Traefik dashboard | ✅ | none | ❌ | ✅ | ❌ |
| Backrest | ✅ | none | ❌ | ✅ | ❌ |
| Glance (`home`) | ✅ | none | ❌ | ✅ | ❌ |
| Uptime Kuma | ✅ | app login | ❌ | ✅ | ❌ |
| Transmission | ✅ | none | ❌ | ✅ | ❌ |
| Sure | ✅ | app login | ❌ | ✅ | ❌ |
| TeslaMate | ✅ | none | ❌ | ✅ | ❌ |
| Gallery | ✅ | app login | ❌ | ✅ | ❌ |
| Scrypted | ✅ | app login | ❌ | ✅ | ❌ |
| Amane | ✅ | app login | ❌ | ✅ | ❌ |
| Virtue | ✅ | Jellyfin | ❌ | ✅ | ✅ |
| Jellyfin | ❌ | Jellyfin | ❌ | ✅ | ✅ |
| Home Assistant | ❌ | HA auth | ❌ | ✅ | ✅ |
| BookOrbit | ❌ | Pocket ID OIDC | ❌ | ✅ | ✅ |
| Headscale | ❌ | Pocket ID OIDC | ✅ | ✅ | ✅ |
| Headplane | ❌ | Pocket ID OIDC | ❌ | ✅ | ❌ |
| Pocket ID | ❌ | passkey | ✅ | allowed users | ❌ |
| FoundryVTT | ❌ | app auth | when deployed | ✅ | ✅ |

Headplane and Headscale are separate hosts served by the Headscale compose
project. Pocket ID signups are disabled; only existing Pocket ID users can log
in. BookOrbit, Home Assistant, Jellyfin, and Headscale do **not**
pass through Tinyauth and must be audited at their own auth layer.

### Tinyauth ACL matrix

`TINYAUTH_AUTH_ACLS_POLICY=deny`. Each protected app sets its exact domain, a
non-empty OAuth whitelist, and its required Pocket ID group.

| App ID | Host | Groups |
|--------|------|--------|
| `backups` | `backups.<NEXUS_DOMAIN>` | `admins` |
| `sure` | `sure.<NEXUS_DOMAIN>` | `admins` |
| `teslamate` | `teslamate.<NEXUS_DOMAIN>` | `admins` |
| `transmission` | `transmission.<NEXUS_DOMAIN>` | `admins` |
| `traefik` | `traefik.<NEXUS_DOMAIN>` | `admins` |
| `uptime` | `uptime.<NEXUS_DOMAIN>` | `admins` |
| `home` | `home.<NEXUS_DOMAIN>` | `admins` |
| `gallery` | `gallery.<NEXUS_DOMAIN>` | `admins` |
| `amane` | `amane.<NEXUS_DOMAIN>` | `admins` |
| `virtue` | `virtue.<NEXUS_DOMAIN>` | `admins,members` |
| `scrypted` | `scrypted.<NEXUS_DOMAIN>` | `admins` |

**Why the whitelist is `/.+/`:** Tinyauth evaluates the per-app OAuth whitelist
before the group rule. With `deny` and an empty whitelist, every OAuth user is
rejected before groups are checked. The whitelist is therefore a pass-through;
`OAUTH_GROUPS` is the authorization gate. Do not remove either value.

**Residual:** Tinyauth matches ACLs by `X-Forwarded-Host`. Traffic that does not
pass through Traefik must not be able to reach `tinyauth:3000`; network
isolation is tracked separately.

---

## Configuration

Headscale group membership is configured in `config/secrets.enc.yml` and
rendered to `tailscale/acl.hujson` at deploy time. Tinyauth ACLs are static
environment variables in `services/tinyauth/docker-compose.yml`.

### Headscale ACL (via `tailscale/acl.hujson`)

Network-level access control applied directly by Headscale:
- **Groups**: Who belongs to which role
- **ACLs**: Who can reach the server (admins: all ports, others: 80/443)
- **SSH**: Who can SSH into the server (admins only)
- **DNS**: Tailscale nameservers (100.100.100.100)

### Tinyauth ACLs

Tinyauth is the ForwardAuth provider for `tinyauth-chain`. It relies on Pocket
ID group claims (`groups` scope) and `TINYAUTH_AUTH_ACLS_POLICY=deny`.

- `TINYAUTH_AUTH_TRUSTEDPROXIES` must be Traefik's static IP on `nexus_auth`; update it if that IP changes.
- `TINYAUTH_OAUTH_WHITELIST` must be non-empty. Tinyauth checks it at the OAuth
  callback; with `deny` and an empty value, every login is rejected before app
  ACLs run. It is `/.+/` so Pocket ID users can authenticate; app groups still
  authorize access.
- Every protected app must set `CONFIG_DOMAIN`, `OAUTH_GROUPS`, and a
  non-empty `OAUTH_WHITELIST`.
- `virtue` is the only app that currently allows `members`.
- Adding an app to `tinyauth-chain` without adding its ACL will deny access
  (fail closed).

### OIDC and own-auth apps

These apps do not use Tinyauth and must be secured at their own layer:

| App | Auth |
|-----|------|
| Pocket ID | Passkeys; signups disabled |
| Headscale / Headplane | Pocket ID OIDC |
| BookOrbit | Pocket ID OIDC |
| Home Assistant | HA user auth (MFA not yet enrolled) |
| Jellyfin / Virtue | Jellyfin user auth |
| FoundryVTT | App auth |

---

## SSH Access

SSH is only accessible via Tailscale (no port forwarding).

```bash
# Connect via Tailscale
ssh user@server.tailnet-name.ts.net

# Or via Tailscale IP
ssh user@100.x.y.z
```

Only `admins` group has SSH access (configured in ACL policy).

### How SSH auth actually works

Authentication is handled by **Tailscale SSH**, not the host's `sshd`:

- `tailscaled` intercepts port 22 on the Tailscale (`100.x`) interface and
  authenticates you against your tailnet identity plus the `ssh` block in the
  ACL policy (`terraform/tailscale.tf` → `local.ssh_rules`).
- This requires the server to run with Tailscale SSH enabled (`RunSSH: true`),
  set via `--ssh` on `tailscale up` (or `tailscale set --ssh`).
- The host `~/.ssh/authorized_keys` and its SSH keys are **not** used for
  Tailscale connections. They only matter for direct (non-Tailscale) SSH.

### Troubleshooting: `Permission denied (publickey)` over Tailscale

This almost always means **Tailscale SSH got disabled** and the connection fell
through to the host `sshd`, which then rejects the key.

Root cause: `tailscale up` resets any pref not passed on the command line.
Re-running the tag command **without** `--ssh` (e.g. after a reinstall,
restart, or `up` re-run) silently flips `RunSSH` back to `false`.

Diagnose and fix on the server (needs an existing session — direct/local SSH,
or physical access):

```bash
# 1. Confirm the cause — should print "true"; if "false", that's the bug
tailscale debug prefs | grep RunSSH

# 2. Re-enable Tailscale SSH without disturbing other prefs
sudo tailscale set --ssh

# 3. Confirm the node is still tagged and the ACL allows you
tailscale status --json | grep -A2 '"Tags"'   # expect tag:nexus-server
```

Because the ACL rule uses `action = "accept"` (not `"check"`), reconnecting
works immediately — no re-auth prompt.

---

## Adding Users

### Add to Existing Group

1. Edit `config/secrets.enc.yml`:
   ```yaml
   tailscale_users:
     members:
       - friend1@gmail.com
       - newuser@gmail.com  # Add new user
   ```
2. Run `inv deploy` (OpenTofu updates ACL automatically)
3. Invite user to your tailnet

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't access any service | Check `tailscale status`, verify you're connected |
| DNS not resolving | Check split DNS in Tailscale admin |
| Legitimate site blocked | Check Tailscale DNS settings |
| 403 Forbidden | Check the app’s `OAUTH_GROUPS` in Tinyauth and the user’s Pocket ID group |
| SSH denied | Verify you're in `admins` group |
| SSH `Permission denied (publickey)` over Tailscale | Tailscale SSH is off — `tailscale debug prefs \| grep RunSSH`, fix with `sudo tailscale set --ssh` (see [SSH Access](#ssh-access)) |

### Debug Commands

```bash
# Check Tailscale status
tailscale status

# Check your IP
tailscale ip

# Check if you can reach server
tailscale ping <server-hostname>

# View service logs
```
