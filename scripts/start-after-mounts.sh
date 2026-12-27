#!/usr/bin/env bash
# start-after-mounts.sh — Wait for external NAS storage and Docker, then
# reconcile compose services.
#
# OrbStack starts containers at login before macOS finishes mounting external
# volumes, so NAS-backed containers fail with mount errors and do not retry.
# This LaunchAgent waits for the NAS mount and Docker daemon, then runs
# `docker compose up -d` to bring up anything that failed during boot.
#
# Usage: start-after-mounts.sh [repo_root] [nas_directory]

set -euo pipefail

export PATH="$HOME/.local/bin:$HOME/.orbstack/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="${1:-$(cd "$SCRIPT_DIR/.." && pwd)}"
NAS_DIR="${2:-/Volumes/NAS}"
WAIT_SECONDS="${START_AFTER_MOUNTS_WAIT_SECONDS:-900}"

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') [start-after-mounts] $*"; }

deadline=$((SECONDS + WAIT_SECONDS))
wait_for() {
    local description=$1
    shift
    local logged=0
    until "$@"; do
        if (( SECONDS >= deadline )); then
            log "ERROR: timed out after ${WAIT_SECONDS}s waiting for ${description}"
            exit 1
        fi
        if (( logged == 0 )); then
            log "Waiting for ${description}..."
            logged=1
        fi
        sleep 5
    done
}

nas_ready() {
    [[ -d "$NAS_DIR" && -d "$NAS_DIR/Backups" ]]
}

docker_ready() {
    docker info >/dev/null 2>&1
}

wait_for "NAS mount at ${NAS_DIR}" nas_ready
wait_for "Docker daemon" docker_ready

cd "$ROOT"
log "Storage and Docker ready; reconciling compose services"
docker compose up -d
log "Done"
