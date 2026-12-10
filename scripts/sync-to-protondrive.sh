#!/usr/bin/env bash
# =============================================================================
# TEMPORARY WORKAROUND - ProtonDrive Backup via rsync
# =============================================================================
# Rsyncs a local directory to a ProtonDrive-mounted destination.
# Used for both restic backup repos and raw user data (bookorbit).
# This is a workaround until rclone adds ProtonDrive support.
#
# Migration to rclone (when available):
#   1. Add a ProtonDrive rclone remote: rclone config
#   2. For restic repos: add a third repo in services/backups/config.json.j2
#   3. For raw data: add rclone sync tasks to the deploy tooling
#   4. Clear protondrive_sync_directory in vault — deploy removes the crontabs
#   5. Delete this script
#
# Usage: sync-to-protondrive.sh <source_dir> <dest_dir> [container...]
#   Containers (optional): stopped before sync, restarted after (even on failure).
# Schedule: 30 3 * * * /path/to/nexus/scripts/sync-to-protondrive.sh <src> <dest>
#
# Failures fire a critical alert to Discord via DISCORD_WEBHOOK_URL
# (loaded from environment or repo root .env).
# =============================================================================

set -euo pipefail

# macOS: extend PATH to cover Docker Desktop (/usr/local/bin), Homebrew (/opt/homebrew/bin),
# and OrbStack (~/.orbstack/bin). On Linux, docker is on system PATH via package manager.
if [[ "$(uname)" == "Darwin" ]]; then
    export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.orbstack/bin:$HOME/.local/bin:$PATH"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${SCRIPT_DIR}/../.env"

SOURCE_DIR="${1:?Usage: sync-to-protondrive.sh <source_dir> <dest_dir> [container...]}"
DEST_DIR="${2:?Usage: sync-to-protondrive.sh <source_dir> <dest_dir> [container...]}"
shift 2
CONTAINERS=("$@")
STOPPED_CONTAINERS=()
TAG="$(basename "$SOURCE_DIR")"
LOCK_DIR="/tmp/nexus-protondrive-${TAG}.lock"
GLOBAL_LOCK_DIR="/tmp/nexus-protondrive-global.lock"
MARKER="/tmp/nexus-protondrive-${TAG}.last-success"
LOCK_OWNED=0
GLOBAL_LOCK_OWNED=0
if [[ -z "${DISCORD_WEBHOOK_URL:-}" && -f "$ENV_FILE" ]]; then
    DISCORD_WEBHOOK_URL="$(grep -E '^DISCORD_WEBHOOK_URL=' "$ENV_FILE" | head -n1 | cut -d= -f2- || true)"
fi
FAILURE_REASON=""

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$TAG] $*"
}

fire_failed_alert() {
    local reason="$1"
    if [[ -z "${DISCORD_WEBHOOK_URL:-}" ]]; then
        log "WARNING: DISCORD_WEBHOOK_URL not set; skipping Discord alert"
        return 0
    fi

    # Basic JSON escaping: backslashes first, then quotes, then collapse newlines
    local escaped="${reason//\\/\\\\}"
    escaped="${escaped//\"/\\\"}"
    escaped="${escaped//$'\n'/ }"

    local payload
    payload="$(jq -cn --arg title "🚨 ProtonDrive sync failed (${TAG})" --arg description "${reason}" \
        '{username:"Nexus Backup Sync", embeds:[{title:$title, description:$description, color:15158332}]}')"
    curl --silent --max-time 10 \
        --request POST "${DISCORD_WEBHOOK_URL}" \
        --header "Content-Type: application/json" \
        --data "${payload}" || log "WARNING: Failed to send Discord webhook alert"
}

on_exit() {
    local exit_code=$?
    set +e
    if [ "$LOCK_OWNED" -eq 1 ]; then
        rmdir "$LOCK_DIR" 2>/dev/null || true
    fi
    if [ "$GLOBAL_LOCK_OWNED" -eq 1 ]; then
        rmdir "$GLOBAL_LOCK_DIR" 2>/dev/null || true
    fi
    if [ ${#STOPPED_CONTAINERS[@]} -gt 0 ]; then
        log "Starting containers: ${STOPPED_CONTAINERS[*]}"
        docker start "${STOPPED_CONTAINERS[@]}" || log "WARNING: Some containers failed to start"
    fi
    if [ $exit_code -ne 0 ]; then
        local reason="${FAILURE_REASON:-exited with code $exit_code}"
        log "FAILED: $reason"
        fire_failed_alert "$reason"
    fi
}

trap on_exit EXIT

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    log "Another sync is already running; skipping"
    exit 0
fi
LOCK_OWNED=1

# Serialize the two ProtonDrive jobs; concurrent FileProvider scans deadlock.
GLOBAL_WAIT=0
while ! mkdir "$GLOBAL_LOCK_DIR" 2>/dev/null; do
    if [ "$GLOBAL_WAIT" -ge 7200 ]; then
        FAILURE_REASON="timed out waiting for another ProtonDrive sync (global lock)"
        exit 1
    fi
    [ $((GLOBAL_WAIT % 300)) -eq 0 ] && log "Another ProtonDrive sync is running; waiting..."
    sleep 30
    GLOBAL_WAIT=$((GLOBAL_WAIT + 30))
done
GLOBAL_LOCK_OWNED=1

if [ ! -d "$SOURCE_DIR" ]; then
    FAILURE_REASON="source directory does not exist: $SOURCE_DIR"
    exit 1
fi

if ! mkdir -p "$DEST_DIR"; then
    FAILURE_REASON="could not create destination $DEST_DIR — is Proton Drive Bridge running and mounted?"
    exit 1
fi

# LaunchAgents cannot use the unsigned Homebrew rsync (TCC blocks it on
# protected volumes); the Apple-signed system rsync is permitted. -rlt is
# portable across both. --delete stays off until a full clean run is verified.
RSYNC_BIN="/usr/bin/rsync"
if [ ! -x "$RSYNC_BIN" ]; then
    FAILURE_REASON="system rsync not found at $RSYNC_BIN"
    exit 1
fi

# The FileProvider path stays writable when the app is stopped, but writes
# stall and rsync eventually times out. Ensure Proton Drive is running.
if ! pgrep -f '/Proton Drive.app/Contents/MacOS/Proton Drive' >/dev/null; then
    log "Proton Drive app is not running; starting it"
    open -a "Proton Drive" 2>/dev/null || true
    for _ in $(seq 1 20); do
        pgrep -f '/Proton Drive.app/Contents/MacOS/Proton Drive' >/dev/null && break
        sleep 1
    done
fi
if ! pgrep -f '/Proton Drive.app/Contents/MacOS/Proton Drive' >/dev/null; then
    FAILURE_REASON="Proton Drive app is not running; open it and retry"
    exit 1
fi

if [ ${#CONTAINERS[@]} -gt 0 ]; then
  for container in "${CONTAINERS[@]}"; do
    if ! docker inspect "$container" >/dev/null 2>&1; then
        log "Skipping missing container: $container"
        continue
    fi
    if [ "$(docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null)" = "true" ]; then
        STOPPED_CONTAINERS+=("$container")
    fi
  done
fi

if [ ${#STOPPED_CONTAINERS[@]} -gt 0 ]; then
    log "Stopping containers: ${STOPPED_CONTAINERS[*]}"
    docker stop "${STOPPED_CONTAINERS[@]}" || log "WARNING: Failed to stop some containers"
fi

log "Starting rsync: $SOURCE_DIR -> $DEST_DIR"

# Sync top-level entries separately. A single full-tree run can block for
# minutes in the ProtonDrive FileProvider; per-entry runs keep progress
# bounded and let one bad subtree fail without losing the rest.
sync_failures=0
rsync_out=""

set +e
while IFS= read -r -d '' entry; do
    name=$(basename "$entry")
    log "Syncing $name"
    # Do not wrap this in Homebrew's timeout: it would become the TCC
    # responsible process and the Apple-signed rsync would lose access.
    rsync_out=$("$RSYNC_BIN" -rlt --whole-file --timeout=1800 \
        --exclude='locks/**' \
        --exclude='.DS_Store' \
        --exclude='.nexus-last-sync' \
        "$entry" "$DEST_DIR/" 2>&1)
    rsync_code=$?
    if [ $rsync_code -ne 0 ] && [ $rsync_code -ne 24 ]; then
        log "WARNING: $name failed (exit $rsync_code): ${rsync_out:-no output}"
        sync_failures=$((sync_failures + 1))
    fi
done < <(find "$SOURCE_DIR" -mindepth 1 -maxdepth 1 -print0)
set -e

if [ $sync_failures -gt 0 ]; then
    FAILURE_REASON="$sync_failures top-level item(s) failed; last output: ${rsync_out:-none}"
    exit 1
fi

date -u +%FT%TZ > "$MARKER"
log "Sync complete"
