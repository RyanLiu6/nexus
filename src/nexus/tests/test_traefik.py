from typing import Any

import pytest
import yaml

from nexus.services import discover_services

TRAEFIK_SERVICE_PATH = discover_services()["traefik"].path
TRAEFIK_COMPOSE_PATH = TRAEFIK_SERVICE_PATH / "docker-compose.yml"
TRAEFIK_CONFIG_PATH = TRAEFIK_SERVICE_PATH / "traefik.yml"

TRAEFIK_NETWORKS = {
    "nexus",
    "nexus_auth",
    "nexus_backrest",
    "nexus_teslamate",
    "nexus_glance",
    "nexus_socket",
    "nexus_transmission",
}


@pytest.fixture
def compose_config() -> dict[str, Any]:
    with open(TRAEFIK_COMPOSE_PATH) as f:
        return dict(yaml.safe_load(f))


@pytest.fixture
def traefik_config() -> dict[str, Any]:
    with open(TRAEFIK_CONFIG_PATH) as f:
        return dict(yaml.safe_load(f))


class TestTraefikDockerCompose:
    def test_no_new_privileges(self, compose_config: dict[str, Any]) -> None:
        security_opt = compose_config["services"]["traefik"].get("security_opt", [])
        assert "no-new-privileges:true" in security_opt

    def test_no_raw_docker_socket(self, compose_config: dict[str, Any]) -> None:
        volumes = compose_config["services"]["traefik"]["volumes"]
        assert not any("docker.sock" in volume for volume in volumes)

    def test_socket_proxy_config(self, compose_config: dict[str, Any]) -> None:
        proxy = compose_config["services"]["socket-proxy"]
        volumes = proxy["volumes"]
        assert any("docker.sock" in volume and ":ro" in volume for volume in volumes)
        assert proxy.get("read_only") is True
        assert "no-new-privileges:true" in proxy.get("security_opt", [])
        assert [str(port) for port in proxy.get("ports", [])] == ["127.0.0.1:2375:2375"]

        environment = proxy["environment"]
        assert str(environment["CONTAINERS"]) == "1"
        assert str(environment["EVENTS"]) == "1"
        assert str(environment["PING"]) == "1"
        assert str(environment["VERSION"]) == "1"
        assert str(environment["POST"]) == "0"
        assert str(environment["ALL"]) == "0"

    def test_socket_proxy_only_on_socket_network(
        self, compose_config: dict[str, Any]
    ) -> None:
        proxy = compose_config["services"]["socket-proxy"]
        assert proxy["networks"] == ["nexus_socket"]

    def test_traefik_joins_segmented_networks(
        self, compose_config: dict[str, Any]
    ) -> None:
        networks = set(compose_config["services"]["traefik"]["networks"])
        assert networks == TRAEFIK_NETWORKS

    def test_ports_80_and_443_exposed(self, compose_config: dict[str, Any]) -> None:
        ports = compose_config["services"]["traefik"]["ports"]
        port_strings = [str(p) for p in ports]
        assert any("80:80" in p for p in port_strings), "Port 80 not exposed"
        assert any("443:443" in p for p in port_strings), "Port 443 not exposed"

    def test_insecure_api_port_not_published(
        self, compose_config: dict[str, Any]
    ) -> None:
        ports = [str(port) for port in compose_config["services"]["traefik"]["ports"]]
        assert not any("8080" in port for port in ports)


class TestTraefikConfiguration:
    def test_api_insecure_disabled(self, traefik_config: dict[str, Any]) -> None:
        assert traefik_config["api"]["insecure"] is False

    def test_docker_provider_uses_socket_proxy(
        self, traefik_config: dict[str, Any]
    ) -> None:
        provider = traefik_config["providers"]["docker"]
        assert provider["endpoint"] == "tcp://socket-proxy:2375"

    def test_access_log_drops_headers(self, traefik_config: dict[str, Any]) -> None:
        access_log = traefik_config["accessLog"]
        assert access_log["format"] == "json"
        assert access_log["fields"]["headers"]["defaultMode"] == "drop"
