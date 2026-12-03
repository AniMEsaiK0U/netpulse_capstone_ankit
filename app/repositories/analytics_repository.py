from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


def get_device_analytics(session: Session) -> dict:
    grouped = session.execute(
        select(DeviceRow.device_type, DeviceRow.status, func.count())
        .where(or_(DeviceRow.status == "online", DeviceRow.status == "offline"))
        .group_by(DeviceRow.device_type, DeviceRow.status)
        .order_by(DeviceRow.device_type, DeviceRow.status)
    ).all()
    types = {}
    for device_type, status, count in grouped:
        counts = types.setdefault(device_type, {"device_type": device_type, "online": 0, "offline": 0})
        counts[status] = count

    totals = session.execute(
        select(
            func.count(DeviceRow.device_id),
            func.coalesce(func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0),
            func.coalesce(func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0),
        )
    ).one()
    alert_counts_query = (
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.alert_id).label("alert_count"))
        .outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .order_by(DeviceRow.device_id)
    )
    alert_counts = [dict(row._mapping) for row in session.execute(alert_counts_query)]
    repeated = [dict(row._mapping) for row in session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.alert_id).label("alert_count"))
        .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .having(func.count(AlertRow.alert_id) > 1)
        .order_by(DeviceRow.device_id)
    )]
    ranked = select(
        AlertRow.alert_id,
        func.row_number().over(
            partition_by=AlertRow.device_id,
            order_by=(AlertRow.timestamp.desc(), AlertRow.alert_id.desc()),
        ).label("rank"),
    ).subquery()
    latest = session.execute(
        select(AlertRow.alert_id, AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
        .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
        .join(ranked, and_(ranked.c.alert_id == AlertRow.alert_id, ranked.c.rank == 1))
        .order_by(AlertRow.timestamp.desc(), AlertRow.alert_id.desc())
    ).all()
    return {
        "total_devices": totals[0], "online_count": totals[1], "offline_count": totals[2],
        "by_type": list(types.values()),
        "total_alerts": session.scalar(select(func.count(AlertRow.alert_id))),
        "alert_counts": alert_counts,
        "repeated_alert_devices": repeated,
        "latest_alerts": [dict(row._mapping) for row in latest],
    }