from typing import Any

import pytest
import yaml

from nexus.services import discover_services

# service -> container -> required isolated network
ISOLATED_CONTAINERS = {
    "backups": {"backrest": "nexus_backrest"},
    "teslamate": {
        "teslamate": "nexus_teslamate",
        "teslamate-db": "nexus_teslamate",
    },
    "glance": {"glance": "nexus_glance"},
    "tinyauth": {"tinyauth": "nexus_auth"},
    "pocket-id": {"pocket-id": "nexus_auth"},
    "headscale": {
        "headscale": "nexus_auth",
        "headplane": "nexus_auth",
    },
    "gluetun": {"gluetun": "nexus_transmission"},
}


def _load_compose(service_name: str) -> dict[str, Any]:
    path = discover_services()[service_name].path / "docker-compose.yml"
    with open(path) as f:
        return dict(yaml.safe_load(f))


@pytest.mark.parametrize(
    ("service_name", "container_name", "network_name"),
    [
        (service, container, network)
        for service, containers in ISOLATED_CONTAINERS.items()
        for container, network in containers.items()
    ],
)
def test_container_isolated_to_private_network(
    service_name: str, container_name: str, network_name: str
) -> None:
    compose = _load_compose(service_name)
    container = compose["services"][container_name]
    assert container["networks"] == [network_name]


@pytest.mark.parametrize(
    ("service_name", "container_name", "network_name"),
    [
        (service, container, network)
        for service, containers in ISOLATED_CONTAINERS.items()
        for container, network in containers.items()
        if container not in {"teslamate-db", "gluetun"}
    ],
)
def test_isolated_web_container_uses_explicit_traefik_network(
    service_name: str, container_name: str, network_name: str
) -> None:
    compose = _load_compose(service_name)
    labels = compose["services"][container_name].get("labels", [])
    assert f"traefik.docker.network={network_name}" in labels


@pytest.mark.parametrize("service_name", ISOLATED_CONTAINERS)
def test_private_network_is_declared_with_stable_name(service_name: str) -> None:
    compose = _load_compose(service_name)
    required = set(ISOLATED_CONTAINERS[service_name].values())
    for network_name in required:
        network = compose["networks"][network_name]
        assert network["name"] == network_name
        assert network["driver"] == "bridge"
