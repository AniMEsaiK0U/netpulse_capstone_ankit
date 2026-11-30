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
    summary = client.get("/devices/summary")
    assert summary.status_code == 200
    assert summary.json() == {
        "total_devices": 1,
        "online_count": 1,
        "offline_count": 0,
        "device_types": ["router"],
    }
    assert client.get("/devices/RTR-101").status_code == 200
    probe = client.get("/devices/RTR-101/probe")
    assert probe.status_code == 200
    assert probe.json() == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
    assert client.get("/devices/RTR-101").json()["status"] == "online"
    assert client.get("/alerts").json() == []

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

    missing_device = client.get("/devices/missing")
    assert missing_device.status_code == 404
    assert missing_device.json() == {"detail": "Device 'missing' not found."}
    missing_probe = client.get("/devices/missing/probe")
    assert missing_probe.status_code == 404
    assert missing_probe.json() == {"detail": "Device 'missing' not found."}
    missing_status = client.patch(
        "/devices/missing/status", json={"status": "offline"}
    )
    assert missing_status.status_code == 404
    assert missing_status.json() == {"detail": "Device 'missing' not found."}
    assert client.post("/devices", json=device).status_code == 201
    duplicate_device = client.post("/devices", json=device)
    assert duplicate_device.status_code == 409
    assert duplicate_device.json() == {
        "detail": "Device 'RTR-101' already exists."
    }
    device["ip_address"] = "999.999.999.999"
    invalid_ip = client.post("/devices", json=device)
    assert invalid_ip.status_code == 422
    assert isinstance(invalid_ip.json()["detail"], list)
    device["ip_address"] = "192.168.10.2"
    device["device_type"] = "firewall"
    assert client.post("/devices", json=device).status_code == 422
    device["device_type"] = "router"
    device["status"] = "unknown"
    assert client.post("/devices", json=device).status_code == 422


def test_openapi_lists_all_seven_endpoints() -> None:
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
        ("get", "/devices/summary"),
        ("get", "/devices/{device_id}"),
        ("get", "/devices/{device_id}/probe"),
        ("patch", "/devices/{device_id}/status"),
        ("get", "/alerts"),
        ("get", "/health"),
    }