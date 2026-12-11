import json
from typing import Any

import pytest
import yaml

from nexus.services import discover_services

BESZEL_COMPOSE_PATH = discover_services()["beszel"].path / "docker-compose.yml"
UPTIME_KUMA_COMPOSE_PATH = (
    discover_services()["uptime-kuma"].path / "docker-compose.yml"
)
TRANSMISSION_COMPOSE_PATH = (
    discover_services()["transmission"].path / "docker-compose.yml"
)
TRANSMISSION_SETTINGS_PATH = discover_services()["transmission"].path / "settings.json"
UPTIME_KUMA_TRANSMISSION_IP = "192.168.158.9"


@pytest.fixture
def beszel_compose() -> dict[str, Any]:
    with open(BESZEL_COMPOSE_PATH) as f:
        return dict(yaml.safe_load(f))


@pytest.fixture
def uptime_kuma_compose() -> dict[str, Any]:
    with open(UPTIME_KUMA_COMPOSE_PATH) as f:
        return dict(yaml.safe_load(f))


class TestBeszelDockerCompose:
    def test_hub_and_agent_present(self, beszel_compose: dict[str, Any]) -> None:
        assert set(beszel_compose["services"].keys()) == {"beszel", "beszel-agent"}

    def test_socket_volume_defined(self, beszel_compose: dict[str, Any]) -> None:
        assert "beszel-socket" in beszel_compose.get("volumes", {})

    def test_agent_uses_socket_proxy(self, beszel_compose: dict[str, Any]) -> None:
        agent = beszel_compose["services"]["beszel-agent"]
        assert agent["environment"]["DOCKER_HOST"] == "tcp://127.0.0.1:2375"
        assert not any("docker.sock" in volume for volume in agent["volumes"])


class TestUptimeKumaDockerCompose:
    def test_uptime_kuma_service_present(
        self, uptime_kuma_compose: dict[str, Any]
    ) -> None:
        assert "uptime-kuma" in uptime_kuma_compose["services"]

    def test_uses_socket_proxy(self, uptime_kuma_compose: dict[str, Any]) -> None:
        uptime = uptime_kuma_compose["services"]["uptime-kuma"]
        assert not any("docker.sock" in volume for volume in uptime["volumes"])
        assert "nexus_socket" in uptime["networks"]

    def test_uses_named_volume_for_sqlite(
        self, uptime_kuma_compose: dict[str, Any]
    ) -> None:
        uptime = uptime_kuma_compose["services"]["uptime-kuma"]
        assert "uptime-kuma-data:/app/data" in uptime["volumes"]
        assert "uptime-kuma-data" in uptime_kuma_compose["volumes"]
        assert not any(
            "Config/uptime-kuma:/app/data" in volume for volume in uptime["volumes"]
        )

    def test_joins_monitored_networks(
        self, uptime_kuma_compose: dict[str, Any]
    ) -> None:
        uptime = uptime_kuma_compose["services"]["uptime-kuma"]
        for network in (
            "nexus_auth",
            "nexus_backrest",
            "nexus_teslamate",
            "nexus_transmission",
        ):
            assert network in uptime["networks"]
        assert (
            uptime["networks"]["nexus_transmission"]["ipv4_address"]
            == UPTIME_KUMA_TRANSMISSION_IP
        )


class TestTransmissionWhitelist:
    def test_compose_whitelist_allows_kuma(self) -> None:
        with open(TRANSMISSION_COMPOSE_PATH) as f:
            compose = yaml.safe_load(f)
        environment = compose["services"]["transmission"]["environment"]
        whitelist = next(
            item for item in environment if str(item).startswith("WHITELIST=")
        )
        assert UPTIME_KUMA_TRANSMISSION_IP in whitelist.split("=", 1)[1].split(",")

    def test_settings_whitelist_allows_kuma(self) -> None:
        with open(TRANSMISSION_SETTINGS_PATH) as f:
            settings = json.load(f)
        assert UPTIME_KUMA_TRANSMISSION_IP in settings["rpc-whitelist"].split(",")
