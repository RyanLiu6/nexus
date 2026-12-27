#!/usr/bin/env python3
"""Sync the SOPS Alarmo PINs into Home Assistant.

The SOPS keys `homeassistant_alarm.pin` and
`homeassistant_alarm.auto_disarm_pin` are authoritative. This script:
1. Decrypts the vault and validates both codes.
2. Reads Alarmo storage and HA secrets.yaml over SSH.
3. If all stored values already match, exits without touching HA.
4. Otherwise stops HA, updates the human user's hash, the automation user's
   hash, and HA's `alarm_auto_disarm_pin` secret as needed, starts HA, and
   verifies the stored values.

The PINs, auto-disarm code, and their hashes are never printed.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from nexus.operations.alarm import (
    AlarmPinError,
    find_user,
    hash_auto_disarm_code,
    hash_pin,
    normalize_auto_disarm_code,
    normalize_pin,
    pin_matches,
    set_secret_value,
    update_user_code,
    update_user_pin,
)
from nexus.utils import read_vault

ROOT = Path(__file__).resolve().parent.parent
VAULT_PATH = ROOT / "config" / "secrets.enc.yml"
HA_HOST = os.environ.get("HA_HOST", "ha")
HA_CONFIG = "/mnt/data/supervisor/homeassistant"
STORAGE_PATH = f"{HA_CONFIG}/.storage/alarmo.storage"
SECRETS_PATH = f"{HA_CONFIG}/secrets.yaml"
SECRET_KEY = "alarm_auto_disarm_pin"
USER_NAME = os.environ.get("HA_ALARM_USER", "Ryan")
AUTOMATION_USER_NAME = os.environ.get("HA_ALARM_AUTOMATION_USER", "Automation 07:00")
CONTAINER = "homeassistant"


def _ssh(command: str, *, input_text: str | None = None) -> str:
    """Run a command on the HAOS host and return stdout."""
    result = subprocess.run(
        ["ssh", HA_HOST, command],
        input=input_text,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def _read_remote(path: str) -> str:
    return _ssh(f"cat {shlex.quote(path)}")


def _write_remote(path: str, content: str) -> None:
    _ssh(f"umask 077; cat > {shlex.quote(path)}", input_text=content)


def _container_running() -> bool:
    try:
        result = _ssh(
            "docker ps --format '{{.Names}}'",
        )
    except subprocess.CalledProcessError:
        return False
    return CONTAINER in result.splitlines()


def _wait_for_container(running: bool, timeout: int = 60) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _container_running() is running:
            return
        time.sleep(1)
    state = "running" if running else "stopped"
    raise RuntimeError(f"Home Assistant did not reach {state} within {timeout}s")


def _alarm_codes(vault: dict[str, Any]) -> tuple[str, str]:
    try:
        alarm = vault["homeassistant_alarm"]
    except (KeyError, TypeError) as exc:
        raise AlarmPinError(
            "config/secrets.enc.yml is missing homeassistant_alarm"
        ) from exc
    try:
        pin = alarm["pin"]
    except (KeyError, TypeError) as exc:
        raise AlarmPinError(
            "config/secrets.enc.yml is missing homeassistant_alarm.pin"
        ) from exc
    try:
        auto_disarm_pin = alarm["auto_disarm_pin"]
    except (KeyError, TypeError) as exc:
        raise AlarmPinError(
            "config/secrets.enc.yml is missing homeassistant_alarm.auto_disarm_pin"
        ) from exc
    return normalize_pin(str(pin)), normalize_auto_disarm_code(str(auto_disarm_pin))


def _secret_value(text: str, key: str) -> str | None:
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError as exc:
        raise RuntimeError("HA secrets.yaml could not be parsed") from exc
    if not isinstance(data, dict):
        raise RuntimeError("HA secrets.yaml is not a mapping")
    value = data.get(key)
    return None if value is None else str(value)


def sync() -> int:
    """Synchronize the SOPS PINs into Alarmo and HA secrets."""
    pin, auto_disarm_pin = _alarm_codes(read_vault(VAULT_PATH))
    storage: dict[str, Any] = json.loads(_read_remote(STORAGE_PATH))
    human_user = find_user(storage, name=USER_NAME)
    automation_user = find_user(storage, name=AUTOMATION_USER_NAME)
    secrets_text = _read_remote(SECRETS_PATH)

    human_matches = pin_matches(pin, human_user.get("code", ""))
    automation_matches = pin_matches(auto_disarm_pin, automation_user.get("code", ""))
    secret_matches = _secret_value(secrets_text, SECRET_KEY) == auto_disarm_pin

    if human_matches and automation_matches and secret_matches:
        print("Alarm PIN, auto-disarm code, and HA secret already match SOPS.")
        return 0

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    storage_backup = f"{STORAGE_PATH}.bak-{timestamp}"
    secrets_backup = f"{SECRETS_PATH}.bak-{timestamp}"
    updated_storage = storage
    updated_secrets = secrets_text

    if not human_matches:
        updated_storage = update_user_pin(
            updated_storage,
            name=USER_NAME,
            pin_hash=hash_pin(pin),
            pin_length=len(pin),
        )
    if not automation_matches:
        updated_storage = update_user_code(
            updated_storage,
            name=AUTOMATION_USER_NAME,
            code_hash=hash_auto_disarm_code(auto_disarm_pin),
            code_length=len(auto_disarm_pin),
            code_format="text",
        )
    if not secret_matches:
        updated_secrets = set_secret_value(secrets_text, SECRET_KEY, auto_disarm_pin)

    _ssh(
        f"cp {shlex.quote(STORAGE_PATH)} {shlex.quote(storage_backup)} && "
        f"cp {shlex.quote(SECRETS_PATH)} {shlex.quote(secrets_backup)}",
    )
    _ssh("ha core stop")
    _wait_for_container(False)
    try:
        if not human_matches or not automation_matches:
            _write_remote(STORAGE_PATH, json.dumps(updated_storage, indent=2) + "\n")
        if not secret_matches:
            _write_remote(SECRETS_PATH, updated_secrets)
    except Exception:
        _ssh("ha core start")
        _wait_for_container(True)
        raise

    _ssh("ha core start")
    _wait_for_container(True)

    verify_storage: dict[str, Any] = json.loads(_read_remote(STORAGE_PATH))
    verify_human = find_user(verify_storage, user_id=human_user["user_id"])
    verify_automation = find_user(verify_storage, user_id=automation_user["user_id"])
    if not pin_matches(pin, verify_human.get("code", "")):
        raise RuntimeError("Human alarm PIN hash verification failed after restart")
    if not pin_matches(auto_disarm_pin, verify_automation.get("code", "")):
        raise RuntimeError("Auto-disarm code verification failed after restart")
    verify_secret = _secret_value(_read_remote(SECRETS_PATH), SECRET_KEY)
    if verify_secret != auto_disarm_pin:
        raise RuntimeError("HA alarm_auto_disarm_pin secret verification failed")

    changed = [
        label
        for changed, label in (
            (not human_matches, "human PIN"),
            (not automation_matches, "auto-disarm code"),
            (not secret_matches, "HA secret"),
        )
        if changed
    ]
    print(
        f"Updated {', '.join(changed)} from SOPS; HA restarted. "
        f"Backups: {storage_backup}, {secrets_backup}"
    )
    return 0


def main() -> int:
    """Run the sync and report errors without exposing secrets."""
    try:
        return sync()
    except (
        AlarmPinError,
        FileNotFoundError,
        json.JSONDecodeError,
        KeyError,
        RuntimeError,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"Alarm PIN sync failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
