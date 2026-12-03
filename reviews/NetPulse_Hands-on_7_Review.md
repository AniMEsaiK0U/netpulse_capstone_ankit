# NetPulse - Capstone Hands-on 7 Review

## Overview

This hands-on extends the existing FastAPI, SQLAlchemy, SQLite and React application with read-only device and alert analytics. Existing device registration, search, filters, inventory, logging and request tracing remain in place. The sample values below are from this project's local database on 3 December 2026; other databases will differ.

## Schema and API

The existing SQLite tables are:

- `devices`: `device_id` (primary key), `name`, `device_type`, `ip_address`, `status`.
- `alerts`: `alert_id` (primary key), `device_id`, `message`, `timestamp`.

`alerts.device_id` identifies a device, but the schema does not declare a foreign key. The endpoint counts all alert rows in `total_alerts`; joined device counts and latest alerts include only matching devices. Consequently, orphan alerts can make the total differ from the sum of per-device counts.

`GET /analytics/devices` uses the existing SQLite session and request tracing. Its response contains `total_devices`, `online_count`, `offline_count`, `by_type`, `total_alerts`, `alert_counts`, `repeated_alert_devices` and `latest_alerts`. Latest alerts means one most-recent alert per device, ordered newest first; equal timestamps are resolved by the higher alert ID. An empty database returns zero totals and empty lists. Example after the demo seed (long lists abbreviated):

```json
{
  "total_devices": 18,
  "online_count": 13,
  "offline_count": 5,
  "by_type": [
    {"device_type": "router", "online": 4, "offline": 3},
    {"device_type": "server", "online": 4, "offline": 1},
    {"device_type": "switch", "online": 5, "offline": 1}
  ],
  "total_alerts": 5,
  "alert_counts": [{"device_id": "RTR-101", "name": "Branch Router", "alert_count": 2}],
  "repeated_alert_devices": [
    {"device_id": "947fbab8-66d5-43ed-a08b-0be50d55cdc0", "name": "Lab-Router-05", "alert_count": 2},
    {"device_id": "RTR-101", "name": "Branch Router", "alert_count": 2}
  ],
  "latest_alerts": [{"alert_id": 5, "device_id": "c2ec8b0d-8036-4d05-af05-7f44dd4a1a96", "name": "Branch-Router-02", "message": "[NetPulse Hands-on 7 DEMO 4] Device health follow-up", "timestamp": "2026-12-03T09:22:12.161597"}]
}
```

## SQL Concepts

- `COUNT`, `CASE`, `GROUP BY` and `OR` calculate total and per-type online/offline counts. For example, the seven routers comprise four online and three offline devices.
- A `LEFT OUTER JOIN` retains devices without alerts with a count of zero. An `INNER JOIN` associates existing alerts with device names.
- `GROUP BY` and `HAVING COUNT(alert_id) > 1` find Lab-Router-05 and RTR-101, each with two alerts. RTR-101 had one original alert before the demo seed.
- A window-function subquery ranks alerts by timestamp and ID per device. Its `AND` join condition selects rank one, and `ORDER BY` places newer alerts first. The live result has latest IDs 5, 4 and 3.
- Offline status alone does not create an alert: alerts are stored separately.

SQLite `EXPLAIN QUERY PLAN` for the left join scanned the device primary-key index and used an automatic covering index on `alerts.device_id`. The repeated-alert query scanned alerts, looked up device primary keys and used a temporary B-tree for grouping. The latest-alert window scanned alerts, used temporary B-trees for ordering and looked up alerts and devices by primary key. No permanent index was added for this small dataset; re-evaluate with representative production volumes.

## Demo Alerts and Data Safety

From the project root:

```bash
python scripts/seed_demo_alerts.py
python scripts/seed_demo_alerts.py
python scripts/seed_demo_alerts.py --cleanup
```

Each invocation backs up the existing database using SQLite's backup API before writing; backups are stored outside the repository in the sibling `Netpulse-backups` directory. The first, pre-seed backup for this run is `/home/anchauh2615/Netpulse-backups/netpulse-20261203T092212-d7f661ea.db`. Keep it locally; it is not included in Git or the source archive.

The two seed runs both returned IDs `[2, 3, 4, 5]`, demonstrating repeatability. They add four exact, clearly marked demo messages to existing devices without changing device rows or deleting existing alerts. Cleanup removes only those four exact demo messages and takes another backup first. The script requires at least one existing device. SQLite integrity check returned `ok` after seeding. Run cleanup only when the demo is no longer needed; the captured dashboard shows the seeded state.

## Dashboard and Verification

The dashboard fetches the typed analytics response for summary cards, per-type stacked bars, repeated-alert counts and latest-alert cards. It has loading, empty and error states and refreshes analytics after registration. Existing inventory filters and registration remain separate. The Vite proxy forwards analytics requests to FastAPI.

```bash
python -m pytest -q
git diff --check
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix frontend run lint
python -m uvicorn app.main:app --reload
npm --prefix frontend run dev
```

Observed: **34 tests passed**, with one existing Starlette/httpx deprecation warning; frontend build and lint passed; `git diff --check` passed. Tests use isolated SQLite databases for empty and grouped results, join counts, latest timestamp ties, endpoint tracing, repeatable seeding and cleanup. Swagger returned HTTP 200 with the live values. Browser checks covered an empty search, clear filters and the registration dialog; a mocked successful registration triggered an analytics refresh without adding a real device. Desktop and mobile captures were checked; inventory and repeated-alert tables scroll horizontally on narrow screens. Browser click automation stalled in this environment, so control checks used DOM events.

## Evidence

- [Dashboard](../screenshots/hands-on-7/dashboard.png) and [mobile dashboard](../screenshots/hands-on-7/dashboard-mobile.png)
- [Swagger analytics response](../screenshots/hands-on-7/swagger-analytics.png)
- [Pytest transcript](../screenshots/hands-on-7/pytest-output.txt) and [screenshot of the transcript](../screenshots/hands-on-7/pytest-transcript.png)

The pytest image is a browser capture of the recorded terminal transcript, not a screenshot of the terminal window. The PDF's separate PowerShell checkpoint script was not supplied in this workspace; equivalent Git and archive commands are used on Linux. Local SQLite data, backups, dependencies and build output are excluded from the tracked-source archive.