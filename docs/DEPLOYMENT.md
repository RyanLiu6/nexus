# Deployment Guide

Complete setup guide for Nexus homelab. Follow steps 1-8 in order.

## Prerequisites

- Docker 24.0+, Python 3.12+, uv
- Domain with Cloudflare (free tier works)
- Port Forwarding: Configure your router to forward ports `443` (HTTPS) and `26478` (UDP for Headscale) to your server's local IP. Port 80 is explicitly not forwarded by design.
- Pocket ID admin account (for Headscale/Headplane OIDC clients)

---

## Step 1: Install Dependencies

**macOS:**
```bash
brew install --cask docker
brew install cloudflare/cloudflare/cloudflared
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Step 2: Clone & Bootstrap

```bash
git clone <repo-url> ~/dev/nexus
cd ~/dev/nexus
./scripts/bootstrap
```

---

## Step 3: Activate Virtual Environment

**Option A: direnv (recommended)**
```bash
brew install direnv  # or: apt install direnv
echo "layout uv" > .envrc && direnv allow
```

**Option B: Manual**
```bash
source .venv/bin/activate
```

Verify: `invoke --list` should show available tasks.

---

## Step 4: Create Data Directories

The `bootstrap` script automatically creates `~/Data/{Config,Media,Backups}`.

If you want to use a different location, define `NEXUS_DATA_DIRECTORY` **before** running bootstrap or deployment:

```bash
export NEXUS_DATA_DIRECTORY="/path/to/custom/data"
```

Ensure this variable is persistent (add to `.zshrc` or `.envrc`).

---

## Step 5: Initial Setup

```bash
invoke setup
```

This creates the Docker network and copies vault.yml.sample to vault.yml.

---

## Step 6: Configure Secrets

Edit `config/secrets.enc.yml` with your values:

```bash
nano config/secrets.enc.yml
```

**Required:**
```yaml
nexus_root_directory: "/Users/yourname/dev/nexus"
nexus_data_directory: "/Users/yourname/Data"
nexus_domain: "yourdomain.com"
tz: "America/Vancouver"

# Cloudflare tokens (keep these separate; least privilege)
cloudflare_api_token: "account-token"        # OpenTofu: account/tunnel/R2/token access
cloudflare_dns_api_token: "zone-dns-token"   # Traefik ACME + DDNS: Zone:Read, DNS:Edit
cloudflare_zone_id: "your-zone-id"
cloudflare_account_id: "your-account-id"

# Headscale + Headplane OIDC (clients created in Pocket ID)
headscale_oidc_client_id: "your-pocket-id-client-id"
headscale_oidc_client_secret: "your-pocket-id-client-secret"
headplane_oidc_client_id: "your-pocket-id-client-id"
headplane_oidc_client_secret: "your-pocket-id-client-secret"
```

**Where to find these values:**
- Account token: Cloudflare Dashboard → Profile → API Tokens (OpenTofu needs account, tunnel, R2, and token permissions)
- DNS token: zone-scoped token with `Zone:Read` + `DNS:Edit` only (used by Traefik and DDNS)
- Zone ID: Domain Overview page; Account ID: URL bar or Account Settings
- OIDC clients: Pocket ID admin UI → OIDC Clients (callbacks: `https://headscale.<domain>/oidc/callback` and `https://headplane.<domain>/oidc/callback`)

---

## Step 7: Configure Tailscale Users

**Users are configured in vault.yml** (already done in Step 3):

```yaml
tailscale_users:
  admins:
    - your-email@gmail.com
  members:
    - friend@gmail.com
```

Headscale runs locally as a container, coordinating your private network. Browser-based login uses Pocket ID; create the Headscale and Headplane OIDC clients in the Pocket ID UI and store their IDs/secrets in `config/secrets.enc.yml` (see the [OIDC Guide](../services/headscale/OIDC.md)).

---

## Step 8: Deploy

```bash
invoke deploy
```

You'll be prompted for a SOPS age key (save it somewhere secure).

## Step 9: Post-Deployment (one-time)

**Connect your server to local Headscale:**
```bash
sudo tailscale up --login-server https://headscale.<your-domain> --advertise-tags=tag:nexus-server --ssh
```
*Follow the link provided in the terminal and sign in with Pocket ID.*
> `--ssh` is required for SSH access. `tailscale up` resets any pref you omit, so
> re-running this without `--ssh` disables Tailscale SSH and breaks SSH with
> `Permission denied (publickey)`. See [Access Control → SSH Access](ACCESS_CONTROL.md#ssh-access).

**Access your services:**
- Dashboard: `https://home.yourdomain.com` (Pocket ID login, Tailscale only)
- FoundryVTT: `https://foundry.yourdomain.com` (**Public** via port forwarding)
- All other services are accessible only via Tailscale.
- Authentication is handled automatically via Tailscale identity.

---

## Common Commands

```bash
invoke deploy              # Full deployment
invoke up                  # Start containers
invoke down                # Stop containers

sops edit config/secrets.enc.yml  # Edit secrets
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| 404 on all services | Check traefik.yml and middlewares.yml exist |
| Access Denied (403) | Check `tailscale/access-rules.yml` group membership |
| DNS not resolving | Verify Split DNS setup in Tailscale Admin |

**View logs:**
```bash
docker logs traefik
docker logs tinyauth
```

### Power failure recovery

- macOS `pmset autorestart` reboots the host automatically, but user LaunchAgents and OrbStack start only after console login. Enable automatic login if services must recover unattended.
- `com.nexus.start-after-mounts` waits for `${NEXUS_NAS_DIRECTORY}` to mount and Docker to become ready, then runs `docker compose up -d` so containers that started before the NAS mount are reconciled.
- ProtonDrive sync LaunchAgents wait up to 10 minutes for their source directory at login (override with `SOURCE_WAIT_SECONDS`).

---

## Optional: Discord Alerts

1. Create webhook: Discord Server Settings → Integrations → Webhooks
2. Add to `config/secrets.enc.yml`:
   ```yaml
   discord_webhook_url: "https://discord.com/api/webhooks/..."
   ```
3. Run `invoke deploy` (or `uv run python scripts/sync-monitoring-webhooks.py`) to sync the webhook to Beszel and Uptime Kuma automatically.

---

## Optional: Sure AI

**Local (Ollama):**
```bash
brew install ollama
ollama pull qwen2.5:7b
cd services/sure && ollama create ena -f Modelfile
```

Add to vault.yml:
```yaml
sure_openai_access_token: "ollama-local"
sure_openai_uri_base: "http://host.docker.internal:11434/v1"
sure_openai_model: "ena"
```

---

## Disaster Recovery & Wiping the Server

If you ever need to wipe this Mac Mini or migrate to a new machine, your entire infrastructure is codified. As long as you have your `config/secrets.enc.yml` (and the age key to decrypt it) and your `~/Data/Backups` (Restic or ProtonDrive), you can fully restore:

1. **Restore Data**: Copy your `~/Data` directory (specifically `Config`, `Media`, and `Backups`) to the new machine exactly as they were.
2. **Setup Secrets**: Clone this repo and ensure your `config/secrets.enc.yml` is present.
3. **Run Deploy**: Run `./scripts/bootstrap` then `inv deploy`. Terraform will synchronize Cloudflare DNS to your new public IP, and Pyinfra will recreate all `.env` files and containers.
4. **Re-authenticate**: Run the `sudo tailscale up --login-server ...` command on the new host to rejoin the Tailnet. Because your `~/Data/Config/headscale` database was restored, it will recognize the node.

---

## More Documentation

- [Architecture](ARCHITECTURE.md) - System design
- [Access Control](ACCESS_CONTROL.md) - Tailscale & SSH
- [Home Assistant OS (HAVM)](haos-havm-setup.md) - Virtualizing HAOS on Apple Silicon alongside Nexus
- Service READMEs in `services/*/README.md`

## Accepted risk: FileVault disabled

FileVault is **off** on this host (`fdesetup status` confirms). This is an accepted risk for the local development machine, not the backup chain.

- **Residual risk:** powered-off disk theft or local malware running as this user can read the SOPS age key and every mounted secret.
- **Mitigations:** secret files are `0600`, the vault is encrypted with SOPS, no plaintext secrets are committed, and R2/Cloudflare credentials are scoped and rotated on exposure.
- **If the machine or its disk is lost:** rotate the age key, Cloudflare tokens, R2 tokens, and Tinyauth sessions.
- **Revisit:** enable FileVault if the host becomes portable or less physically controlled.

## Accepted risk: Headplane runs as root

Headplane currently runs as root inside its container so it can write its bind-mounted data directory. The UI is reachable only through Traefik + Pocket ID OIDC. This is accepted; revisit if the image supports a non-root user with matching volume ownership.
