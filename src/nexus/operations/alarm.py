"""Alarmo PIN synchronization helpers."""

from __future__ import annotations

import base64
import binascii
import copy
import json
import re
from typing import Any, cast

import bcrypt

BCRYPT_ROUNDS = 10


class AlarmPinError(ValueError):
    """Raised when the Alarmo PIN configuration is invalid."""


def normalize_pin(pin: str) -> str:
    """Validate and return a 4-8 digit Alarmo PIN."""
    normalized = pin.strip()
    if not normalized.isdigit() or not 4 <= len(normalized) <= 8:
        raise AlarmPinError("Alarm PIN must be 4-8 digits")
    return normalized


def normalize_auto_disarm_code(code: str) -> str:
    """Validate and return a non-whitespace auto-disarm code."""
    normalized = code.strip()
    if not 16 <= len(normalized) <= 128 or any(char.isspace() for char in normalized):
        raise AlarmPinError("Auto-disarm code must be 16-128 non-whitespace characters")
    return normalized


def _hash_code(code: str) -> str:
    """Hash an Alarmo code the way Alarmo stores it (base64-encoded bcrypt)."""
    hashed = bcrypt.hashpw(
        code.encode("utf-8"),
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    )
    return base64.b64encode(hashed).decode("ascii")


def hash_pin(pin: str) -> str:
    """Hash a PIN the way Alarmo stores it (base64-encoded bcrypt)."""
    return _hash_code(normalize_pin(pin))


def hash_auto_disarm_code(code: str) -> str:
    """Hash the 07:00 auto-disarm code for Alarmo storage."""
    return _hash_code(normalize_auto_disarm_code(code))


def pin_matches(pin: str, stored_hash: str) -> bool:
    """Return True if the code matches the stored base64 bcrypt hash."""
    try:
        decoded = base64.b64decode(stored_hash)
        return bool(bcrypt.checkpw(pin.encode("utf-8"), decoded))
    except (binascii.Error, TypeError, ValueError):
        return False


def find_user(
    storage: dict[str, Any],
    *,
    name: str | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Return an Alarmo user selected by name or user ID."""
    users = cast(list[dict[str, Any]], storage.get("data", {}).get("users", []))
    for user in users:
        if name is not None and user.get("name") == name:
            return user
        if user_id is not None and user.get("user_id") == user_id:
            return user
    selector = f"name {name!r}" if name is not None else f"ID {user_id!r}"
    raise AlarmPinError(f"Alarmo user with {selector} not found")


def update_user_code(
    storage: dict[str, Any],
    *,
    name: str,
    code_hash: str,
    code_length: int,
    code_format: str,
) -> dict[str, Any]:
    """Return a copy of Alarmo storage with the selected user's code changed."""
    updated = copy.deepcopy(storage)
    user = find_user(updated, name=name)
    user["code"] = code_hash
    user["code_format"] = code_format
    user["code_length"] = code_length
    return updated


def update_user_pin(
    storage: dict[str, Any],
    *,
    name: str,
    pin_hash: str,
    pin_length: int,
) -> dict[str, Any]:
    """Return a copy of Alarmo storage with the selected user's PIN changed."""
    return update_user_code(
        storage,
        name=name,
        code_hash=pin_hash,
        code_length=pin_length,
        code_format="number",
    )


def set_secret_value(text: str, key: str, value: str) -> str:
    """Return secrets YAML text with a top-level key set to value."""
    line = f"{key}: {json.dumps(value)}"
    pattern = re.compile(rf"^{re.escape(key)}[ \t]*:.*$", re.MULTILINE)
    if pattern.search(text):
        return pattern.sub(lambda _match: line, text, count=1)
    prefix = text if not text or text.endswith("\n") else f"{text}\n"
    return f"{prefix}{line}\n"
