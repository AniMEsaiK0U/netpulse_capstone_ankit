from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.db.database import Base, get_session
from app.db.models import AlertRow, DeviceRow
from app.main import create_app
from app.repositories.analytics_repository import get_device_analytics
from scripts.seed_demo_alerts import cleanup_demo_alerts, seed_demo_alerts


def test_analytics_empty_and_grouped_alerts() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        empty = get_device_analytics(session)
        assert empty["total_devices"] == empty["total_alerts"] == 0
        assert empty["by_type"] == empty["latest_alerts"] == []
        session.add_all([
            DeviceRow(device_id="R", name="Router", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="S", name="Switch", device_type="switch", ip_address="10.0.0.2", status="offline"),
            AlertRow(device_id="R", message="first", timestamp=datetime(2026, 1, 1)),
            AlertRow(device_id="R", message="latest", timestamp=datetime(2026, 1, 1)),
        ])
        session.flush()
        result = get_device_analytics(session)
        assert (result["total_devices"], result["online_count"], result["offline_count"]) == (2, 1, 1)
        assert result["by_type"] == [
            {"device_type": "router", "online": 1, "offline": 0},
            {"device_type": "switch", "online": 0, "offline": 1},
        ]
        assert result["total_alerts"] == 2
        assert result["alert_counts"] == [
            {"device_id": "R", "name": "Router", "alert_count": 2},
            {"device_id": "S", "name": "Switch", "alert_count": 0},
        ]
        assert result["repeated_alert_devices"] == result["alert_counts"][:1]
        assert [alert["message"] for alert in result["latest_alerts"]] == ["latest"]
    engine.dispose()


def test_analytics_endpoint_uses_isolated_session() -> None:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: type(
        "TestAdmin", (), {"username": "test-admin", "role": "admin", "is_active": True}
    )()
    def override_session():
        with Session(engine) as session:
            yield session
    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as client:
        response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-test"})
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "analytics-test"
        assert response.json()["total_devices"] == 0
        assert response.json()["alert_counts"] == []
    engine.dispose()


def test_demo_seed_is_repeatable_and_cleanup_preserves_existing_alerts() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([
            DeviceRow(device_id="R", name="Router", device_type="router", ip_address="10.0.0.1", status="offline"),
            DeviceRow(device_id="S", name="Switch", device_type="switch", ip_address="10.0.0.2", status="online"),
            AlertRow(device_id="R", message="existing", timestamp=datetime(2026, 1, 1)),
        ])
        session.flush()
        first = seed_demo_alerts(session)
        assert seed_demo_alerts(session) == first
        result = get_device_analytics(session)
        assert result["total_alerts"] == 5
        assert result["repeated_alert_devices"][0]["alert_count"] == 4
        assert cleanup_demo_alerts(session) == 4
        assert get_device_analytics(session)["total_alerts"] == 1
        assert session.query(DeviceRow).count() == 2
    engine.dispose()