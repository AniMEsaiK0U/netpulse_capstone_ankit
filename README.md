# NetPulse

NetPulse is a small, layered FastAPI device-monitoring API. It stores devices and alerts in memory; all data is reset when the application restarts. It does not contact or monitor real network devices.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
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

The repository interface keeps storage replaceable without moving persistence concerns into the service. This exercise intentionally has no database or persistence layer.

## Tests

Run the service and API tests from the project root:

```bash
python -m pytest -q
```