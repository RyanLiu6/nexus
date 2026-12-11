import pytest
import yaml

from nexus.services import discover_services

TINYAUTH_COMPOSE_PATH = discover_services()["tinyauth"].path / "docker-compose.yml"

# Tinyauth-protected app ID -> required Pocket ID groups.
PROTECTED_APPS = {
    "amane": "admins",
    "backups": "admins",
    "home": "admins",
    "gallery": "admins",
    "scrypted": "admins",
    "sure": "admins",
    "teslamate": "admins",
    "traefik": "admins",
    "transmission": "admins",
    "uptime": "admins",
    "virtue": "admins,members",
}


@pytest.fixture
def environment() -> dict[str, str]:
    with open(TINYAUTH_COMPOSE_PATH) as f:
        compose = yaml.safe_load(f)
    return dict(compose["services"]["tinyauth"]["environment"])


def test_acl_policy_is_deny(environment: dict[str, str]) -> None:
    assert environment["TINYAUTH_AUTH_ACLS_POLICY"] == "deny"


def test_global_oauth_whitelist_is_not_empty(environment: dict[str, str]) -> None:
    # The deny policy also applies to the login-time email whitelist. An empty
    # value rejects the user at the OAuth callback before app ACLs run.
    assert environment["TINYAUTH_OAUTH_WHITELIST"]


def test_every_protected_app_has_an_acl(environment: dict[str, str]) -> None:
    configured = {
        key.removeprefix("TINYAUTH_APPS_").removesuffix("_CONFIG_DOMAIN").lower()
        for key in environment
        if key.startswith("TINYAUTH_APPS_") and key.endswith("_CONFIG_DOMAIN")
    }
    assert configured == set(PROTECTED_APPS)


@pytest.mark.parametrize(("app", "groups"), PROTECTED_APPS.items())
def test_app_acl_domain_groups_and_whitelist(
    environment: dict[str, str], app: str, groups: str
) -> None:
    prefix = f"TINYAUTH_APPS_{app.upper()}_"

    assert environment[f"{prefix}CONFIG_DOMAIN"] == f"{app}.${{NEXUS_DOMAIN}}"
    assert environment[f"{prefix}OAUTH_GROUPS"] == groups
    # Empty whitelist + deny policy rejects every OAuth user before group
    # checks run. Keep a non-empty filter so OAUTH_GROUPS is the gate.
    assert environment[f"{prefix}OAUTH_WHITELIST"]


def test_only_virtue_allows_members(environment: dict[str, str]) -> None:
    member_apps = {
        key.removeprefix("TINYAUTH_APPS_").removesuffix("_OAUTH_GROUPS").lower()
        for key, value in environment.items()
        if key.startswith("TINYAUTH_APPS_")
        and key.endswith("_OAUTH_GROUPS")
        and "members" in value.split(",")
    }
    assert member_apps == {"virtue"}


def test_pocket_id_scopes_include_groups(environment: dict[str, str]) -> None:
    scopes = environment["TINYAUTH_OAUTH_PROVIDERS_POCKETID_SCOPES"].split()
    assert "groups" in scopes
