# Headscale + Headplane OIDC with Pocket ID

Headscale and Headplane authenticate through Pocket ID.

## Create the clients in Pocket ID

1. Sign in to Pocket ID as an admin (`https://oidc.<domain>`).
2. **OIDC Clients → Create**:
   - Headscale, callback `https://headscale.<domain>/oidc/callback`
   - Headplane, callback `https://headplane.<domain>/oidc/callback`
3. Copy each client ID and secret.

## Store the credentials

Add them to `config/secrets.enc.yml`:

```yaml
headscale_oidc_client_id: "..."
headscale_oidc_client_secret: "..."
headplane_oidc_client_id: "..."
headplane_oidc_client_secret: "..."
```

Encrypt the vault (`sops -e -i config/secrets.enc.yml`) and deploy with
`invoke deploy --preset home`.

## Verify

```bash
# Headscale login URL should redirect to Pocket ID
curl -I https://headscale.<domain>/oidc/callback

# Headplane should present Pocket ID login
curl -I https://headplane.<domain>/
```

Then connect a device:

```bash
sudo tailscale up --login-server https://headscale.<domain> \
  --advertise-tags=tag:nexus-server --ssh
```

Only users listed under `tailscale_users` in the vault are accepted by
Headscale.
