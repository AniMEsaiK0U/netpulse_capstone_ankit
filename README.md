# NetPulse

NetPulse is a small, layered FastAPI device-monitoring API. It stores devices and alerts in a local SQLite database using SQLAlchemy, so records persist when the application restarts. The database file is `netpulse.db` and is ignored by Git. The app does not contact or monitor real network devices.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

The API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and the OpenAPI schema is at [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/devices` | Register a device (201; duplicate IDs return 409) |
| GET | `/devices` | List registered devices |
| GET | `/devices/summary` | Count devices by status and list device types |
| GET | `/devices/{device_id}` | Get one device (404 if missing) |
| GET | `/devices/{device_id}/probe` | Simulate reachability for an existing device |
| PATCH | `/devices/{device_id}/status` | Update status (404 if missing) |
| GET | `/alerts` | List offline-transition alerts |
| GET | `/health` | Return `{"status":"ok"}` |

Device types are `router`, `switch`, and `server`. Status values are `online` and `offline`; new devices default to `online`. IP addresses must be IPv4. Invalid request data returns 422.

An alert is recorded only when an existing device changes from online to offline. Registering a device as offline, or repeating an offline update, does not create an alert.

## Architecture

- `app/routes` maps HTTP requests and domain errors to API responses.
- `app/services` enforces device rules and coordinates repository and event behavior.
- `app/repositories` owns the in-memory dictionaries/lists and returns model copies.
- `app/events.py` creates and stores UTC offline-transition alerts through the repository API.
- `app/models.py` defines validated request and response models.
- `app/main.py` wires one shared repository into the application.

The repository interface keeps storage replaceable without moving persistence concerns into the service. The SQLAlchemy repository stages changes in the request-scoped session; the session dependency commits successful requests and rolls back failed ones.

## Runtime Model

FastAPI is the ASGI application, and Uvicorn is the ASGI server that runs it. ASGI supports async request handlers, including the simulated probe. The probe checks device existence in a synchronous FastAPI dependency, then awaits its simulated I/O without performing a synchronous database lookup on the event loop.

This app uses synchronous SQLAlchemy sessions with SQLite. FastAPI runs the synchronous database dependency in its worker threadpool; the dependency scope ends before the response is sent so the transaction commits or rolls back first. WSGI is the older synchronous Python web-server interface and does not provide ASGI's async request model.

## Tests

Run the isolated unit and SQLite repository tests from the project root:

```bash
python -m pytest -q
```

The CRUD demonstration uses a temporary database and does not touch `netpulse.db`:

```bash
python -m examples.sqlite_crud_demo
```