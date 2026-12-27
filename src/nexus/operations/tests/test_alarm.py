"""Tests for Alarmo PIN synchronization helpers."""

from __future__ import annotations

import copy

import pytest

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


@pytest.fixture
def storage() -> dict:
    return {
        "data": {
            "users": [
                {
                    "user_id": "human",
                    "name": "Ryan",
                    "enabled": True,
                    "code": "old-human-hash",
                    "code_format": "number",
                    "code_length": 4,
                    "can_arm": True,
                    "can_disarm": True,
                },
                {
                    "user_id": "automation",
                    "name": "Automation 07:00",
                    "enabled": True,
                    "code": "automation-hash",
                    "code_format": "text",
                    "code_length": 32,
                    "can_arm": False,
                    "can_disarm": True,
                },
            ]
        }
    }


def test_normalize_pin_accepts_digits() -> None:
    assert normalize_pin(" 2326 ") == "2326"
    assert normalize_pin("12345678") == "12345678"


@pytest.mark.parametrize("pin", ["123", "123456789", "abcd", "", "12 34"])
def test_normalize_pin_rejects_invalid(pin: str) -> None:
    with pytest.raises(AlarmPinError):
        normalize_pin(pin)


def test_hash_pin_round_trip() -> None:
    hashed = hash_pin("2326")
    assert pin_matches("2326", hashed)
    assert not pin_matches("2327", hashed)
    assert not pin_matches("2326", "not-a-hash")


def test_update_user_pin_preserves_other_users(storage: dict) -> None:
    original = copy.deepcopy(storage)
    updated = update_user_pin(
        storage,
        name="Ryan",
        pin_hash="new-human-hash",
        pin_length=4,
    )

    human = find_user(updated, name="Ryan")
    automation = find_user(updated, name="Automation 07:00")
    assert human["code"] == "new-human-hash"
    assert human["code_format"] == "number"
    assert human["code_length"] == 4
    assert automation["code"] == "automation-hash"
    assert storage == original


def test_normalize_auto_disarm_code_accepts_hex() -> None:
    code = "0123456789abcdef0123456789abcdef"
    assert normalize_auto_disarm_code(f" {code} ") == code


@pytest.mark.parametrize(
    "code",
    [
        "short",
        "0123456789abcde",
        "0123456789abcdef 0123456789abcdef",
        "a" * 129,
    ],
)
def test_normalize_auto_disarm_code_rejects_invalid(code: str) -> None:
    with pytest.raises(AlarmPinError):
        normalize_auto_disarm_code(code)


def test_hash_auto_disarm_code_round_trip() -> None:
    code = "0123456789abcdef0123456789abcdef"
    hashed = hash_auto_disarm_code(code)
    assert pin_matches(code, hashed)
    assert not pin_matches("x" * 32, hashed)


def test_update_user_code_sets_format_and_preserves_other_users(storage: dict) -> None:
    original = copy.deepcopy(storage)
    updated = update_user_code(
        storage,
        name="Automation 07:00",
        code_hash="new-automation-hash",
        code_length=32,
        code_format="text",
    )

    human = find_user(updated, name="Ryan")
    automation = find_user(updated, name="Automation 07:00")
    assert automation["code"] == "new-automation-hash"
    assert automation["code_format"] == "text"
    assert automation["code_length"] == 32
    assert human["code"] == "old-human-hash"
    assert storage == original


def test_set_secret_value_replaces_existing_key() -> None:
    text = "# comment\nother: keep\nalarm_auto_disarm_pin: old\n"
    assert set_secret_value(text, "alarm_auto_disarm_pin", "abc123") == (
        '# comment\nother: keep\nalarm_auto_disarm_pin: "abc123"\n'
    )


def test_set_secret_value_appends_missing_key() -> None:
    text = "# comment\nother: keep"
    assert set_secret_value(text, "alarm_auto_disarm_pin", "abc123") == (
        '# comment\nother: keep\nalarm_auto_disarm_pin: "abc123"\n'
    )


def test_find_user_missing_raises(storage: dict) -> None:
    with pytest.raises(AlarmPinError):
        find_user(storage, name="Missing")
