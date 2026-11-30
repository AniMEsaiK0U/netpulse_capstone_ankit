from fastapi.testclient import TestClient

from app.main import create_app
from app.repositories.device_repository import InMemoryDeviceRepository


def test_device_and_alert_endpoints() -> None:
    client = TestClient(create_app(InMemoryDeviceRepository()))
    device = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    }

    created = client.post("/devices", json=device)
    assert created.status_code == 201
    assert created.json()["status"] == "online"
    assert client.get("/devices").json()[0]["device_id"] == "RTR-101"
    assert client.get("/devices/RTR-101").status_code == 200

    assert client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    ).status_code == 200
    assert client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    ).status_code == 200
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/health").json() == {"status": "ok"}


def test_errors_and_invalid_input() -> None:
    client = TestClient(create_app(InMemoryDeviceRepository()))
    device = {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
    }

    assert client.get("/devices/missing").status_code == 404
    assert client.patch(
        "/devices/missing/status", json={"status": "offline"}
    ).status_code == 404
    assert client.post("/devices", json=device).status_code == 201
    assert client.post("/devices", json=device).status_code == 409
    device["ip_address"] = "999.999.999.999"
    assert client.post("/devices", json=device).status_code == 422
    device["ip_address"] = "192.168.10.2"
    device["device_type"] = "firewall"
    assert client.post("/devices", json=device).status_code == 422
    device["device_type"] = "router"
    device["status"] = "unknown"
    assert client.post("/devices", json=device).status_code == 422


def test_openapi_lists_all_six_endpoints() -> None:
    client = TestClient(create_app(InMemoryDeviceRepository()))

    paths = client.get("/openapi.json").json()["paths"]

    operations = {
        (method, path)
        for path, path_operations in paths.items()
        for method in path_operations
    }

    assert operations == {
        ("post", "/devices"),
        ("get", "/devices"),
        ("get", "/devices/{device_id}"),
        ("patch", "/devices/{device_id}/status"),
        ("get", "/alerts"),
        ("get", "/health"),
    }