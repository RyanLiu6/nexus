# =============================================================================
# Cloudflare R2 Storage
# =============================================================================
# Provisions R2 buckets and API tokens for S3-compatible access.
# Credentials are output for injection into PyInfra/service configuration.

# Get available permission groups (account-scoped; requires "Account API Tokens Read")
data "cloudflare_account_api_token_permission_groups_list" "all" {
  account_id = var.cloudflare_account_id
}

# =============================================================================
# Foundry VTT R2 Storage
# =============================================================================
# Access policy: Private by default. Cloudflare R2 buckets have no public access
# unless an R2.dev subdomain or custom domain is explicitly enabled - neither is
# configured here. Access is restricted to the scoped API token below.
# No CORS or public access configured.

resource "cloudflare_r2_bucket" "foundry" {
  account_id = var.cloudflare_account_id
  name       = "foundry-assets"
  location   = "WNAM"  # Western North America
}

resource "cloudflare_account_token" "foundry_r2_access" {
  account_id = var.cloudflare_account_id
  name       = "foundry-r2-access"

  policies = [{
    permission_groups = [
      { id = one([for p in data.cloudflare_account_api_token_permission_groups_list.all.result : p.id if p.name == "Workers R2 Storage Bucket Item Read"]) },
      { id = one([for p in data.cloudflare_account_api_token_permission_groups_list.all.result : p.id if p.name == "Workers R2 Storage Bucket Item Write"]) },
    ]
    resources = jsonencode({
      "com.cloudflare.edge.r2.bucket.${var.cloudflare_account_id}_default_${cloudflare_r2_bucket.foundry.name}" = "*"
    })
    effect = "allow"
  }]
}

output "foundry_r2_endpoint" {
  description = "R2 S3-compatible endpoint URL"
  value       = "https://${var.cloudflare_account_id}.r2.cloudflarestorage.com"
  sensitive   = true
}

output "foundry_r2_access_key" {
  description = "R2 access key ID (API token ID)"
  value       = cloudflare_account_token.foundry_r2_access.id
  sensitive   = true
}

output "foundry_r2_secret_key" {
  description = "R2 secret access key (SHA-256 hash of API token value)"
  value       = sha256(cloudflare_account_token.foundry_r2_access.value)
  sensitive   = true
}

output "foundry_r2_bucket" {
  description = "R2 bucket name"
  value       = cloudflare_r2_bucket.foundry.name
}

# =============================================================================
# Backups R2 Storage
# =============================================================================
# Access policy: Private by default. Cloudflare R2 buckets have no public access
# unless an R2.dev subdomain or custom domain is explicitly enabled - neither is
# configured here. Access is restricted to the scoped API token below.
# No CORS or public access configured.

resource "cloudflare_r2_bucket" "backups" {
  account_id = var.cloudflare_account_id
  name       = "nexus-backups"
  location   = "WNAM"  # Western North America
}

resource "cloudflare_account_token" "backups_r2_access" {
  account_id = var.cloudflare_account_id
  name       = "backups-r2-access"

  policies = [{
    permission_groups = [
      { id = one([for p in data.cloudflare_account_api_token_permission_groups_list.all.result : p.id if p.name == "Workers R2 Storage Bucket Item Read"]) },
      { id = one([for p in data.cloudflare_account_api_token_permission_groups_list.all.result : p.id if p.name == "Workers R2 Storage Bucket Item Write"]) },
    ]
    resources = jsonencode({
      "com.cloudflare.edge.r2.bucket.${var.cloudflare_account_id}_default_${cloudflare_r2_bucket.backups.name}" = "*"
    })
    effect = "allow"
  }]
}

output "backups_r2_endpoint" {
  description = "R2 S3-compatible endpoint URL for Backups"
  value       = "https://${var.cloudflare_account_id}.r2.cloudflarestorage.com"
  sensitive   = true
}

output "backups_r2_access_key" {
  description = "Backups R2 access key ID (API token ID)"
  value       = cloudflare_account_token.backups_r2_access.id
  sensitive   = true
}

output "backups_r2_secret_key" {
  description = "Backups R2 secret access key (SHA-256 hash of API token value)"
  value       = sha256(cloudflare_account_token.backups_r2_access.value)
  sensitive   = true
}

output "backups_r2_bucket" {
  description = "Backups R2 bucket name"
  value       = cloudflare_r2_bucket.backups.name
}
