import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


DEMO_MESSAGES = (
    "[NetPulse Hands-on 7 DEMO 1] Connectivity alert",
    "[NetPulse Hands-on 7 DEMO 2] Repeated connectivity alert",
    "[NetPulse Hands-on 7 DEMO 3] Device health alert",
    "[NetPulse Hands-on 7 DEMO 4] Device health follow-up",
)


def seed_demo_alerts(session: Session) -> list[int]:
    devices = session.scalars(select(DeviceRow).order_by(DeviceRow.status, DeviceRow.device_id)).all()
    if not devices:
        raise ValueError("At least one existing device is required to seed demo alerts.")
    existing = {alert.message: alert for alert in session.scalars(
        select(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES))
    )}
    for index, message in enumerate(DEMO_MESSAGES):
        if message not in existing:
            device_index = 0 if index < 2 else (index - 1) % len(devices)
            alert = AlertRow(device_id=devices[device_index].device_id, message=message, timestamp=datetime.now(timezone.utc))
            session.add(alert)
            existing[message] = alert
    session.flush()
    return [existing[message].alert_id for message in DEMO_MESSAGES]


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(delete(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)))
    return result.rowcount


def backup_database() -> Path:
    database = ROOT / "netpulse.db"
    if not database.is_file():
        raise FileNotFoundError(f"Database does not exist: {database}")
    backup_dir = ROOT.parent / "Netpulse-backups"
    backup_dir.mkdir(exist_ok=True)
    backup_path = backup_dir / f"netpulse-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}-{uuid4().hex[:8]}.db"
    with sqlite3.connect(f"file:{database}?mode=ro", uri=True) as source, sqlite3.connect(backup_path) as backup:
        source.backup(backup)
    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up SQLite and seed or remove Hands-on 7 demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only this script's marked demo alerts")
    args = parser.parse_args()
    print(f"Backup: {backup_database()}")
    engine = create_engine(f"sqlite:///{ROOT / 'netpulse.db'}")
    with Session(engine) as session:
        if args.cleanup:
            print(f"Removed demo alerts: {cleanup_demo_alerts(session)}")
        else:
            print(f"Demo alert IDs: {seed_demo_alerts(session)}")
        session.commit()
    engine.dispose()


if __name__ == "__main__":
    main()