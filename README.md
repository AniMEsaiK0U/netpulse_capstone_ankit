# NetPulse

NetPulse is a small, layered FastAPI device-monitoring API. It stores devices and alerts in a local SQLite database using SQLAlchemy, so records persist when the application restarts. The database file is `netpulse.db` and is ignored by Git. The app does not contact or monitor real network devices.

The independent Django project in `django/` is separate from this FastAPI and React workspace.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8001
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

The API documentation is available at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs), and the OpenAPI schema is at [http://127.0.0.1:8001/openapi.json](http://127.0.0.1:8001/openapi.json).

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
| POST | `/auth/login` | Exchange username/password for a 30-minute JWT |
| GET | `/auth/me` | Return the active authenticated user's safe profile |

Device types are `router`, `switch`, and `server`. Status values are `online` and `offline`; new devices default to `online`. IP addresses must be IPv4. Invalid request data returns 422.

An alert is recorded only when an existing device changes from online to offline. Registering a device as offline, or repeating an offline update, does not create an alert.

## Authentication and Demo Accounts

The API uses Argon2 password hashes and HS256 bearer tokens with a 30-minute expiry. `/health`, `/auth/login` and the local API documentation are public. Device, alert and analytics reads require a token; only Admin users may register devices or change device status. The API re-reads the active user and role from SQLite on each request, so deactivation, deletion or role changes apply to existing tokens.

Create an ignored local environment file and replace every placeholder before seeding:

```bash
cp .env.example .env
openssl rand -hex 32
```

Put the generated signing key in `JWT_SECRET_KEY` and set unique `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` values of at least 12 characters in `.env`. Never commit `.env` or include credentials in screenshots. If `JWT_SECRET_KEY` is absent, the process generates a random key; tokens will stop working after a process restart, so configure a stable local key for the demo.

Seed the `admin` and `viewer` accounts without changing existing matching accounts:

```bash
python -m scripts.seed_users
python -m scripts.seed_users
```

The output reports created, existing and total user counts only. The command hashes passwords with Argon2 and skips existing usernames without overwriting their password, role or active state. A fresh database should report two active users after the first run and no new users after the second.

The React app keeps the access token and profile in memory only. Refreshing the page requires signing in again. Admin sees device-write controls; Viewer sees read-only inventory and analytics. The backend remains the authorization boundary.

For the local capstone, start the API and frontend on the documented ports:

```bash
python -m uvicorn app.main:app --reload --port 8001
cd frontend
npm run dev
```

The Vite development proxy forwards `/devices`, `/analytics` and `/auth` to port 8001. CORS allows the two local Vite origins by default; configure `CORS_ORIGINS` for the actual deployed frontend origins.

## Architecture

- `app/routes` maps HTTP requests and domain errors to API responses; `app/routes/auth.py` owns login and profile endpoints.
- `app/services` enforces device rules and coordinates repository and event behavior.
- `app/repositories` provides the in-memory test repository and the SQLAlchemy-backed SQLite repository.
- `app/events.py` creates and stores UTC offline-transition alerts through the repository API.
- `app/models.py` defines validated device and analytics models; `app/schemas.py` contains the authentication-related request and response schemas.
- `app/db/models.py` defines the persisted device, alert, and user rows. Startup calls `Base.metadata.create_all()`, which adds missing tables such as `users` without replacing the SQLite database or existing device and alert tables.
- `app/config.py`, `app/security.py` and `app/auth.py` load local configuration, hash passwords, issue/validate JWTs and enforce current-user/Admin dependencies.
- `app/main.py` wires the SQLAlchemy-backed service by default and supports an injected repository for tests.

The repository interface keeps storage replaceable without moving persistence concerns into the service. The SQLAlchemy repository stages changes in the request-scoped session; the session dependency commits successful requests and rolls back failed ones.

See [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md) for the current control review and known deployment limitations. This local HTTP demo does not implement refresh tokens, token revocation, MFA, password reset or production rate limiting; production use requires HTTPS and deployment-grade secret management.

## Runtime Model

FastAPI is the ASGI application, and Uvicorn is the ASGI server that runs it. ASGI supports async request handlers, including the simulated probe. The probe checks device existence in a synchronous FastAPI dependency, then awaits its simulated I/O without performing a synchronous database lookup on the event loop.

This app uses synchronous SQLAlchemy sessions with SQLite. FastAPI runs the synchronous database dependency in its worker threadpool; the dependency scope ends before the response is sent so the transaction commits or rolls back first. WSGI is the older synchronous Python web-server interface and does not provide ASGI's async request model.

## Structured Logging and Request IDs

Application events are emitted as one JSON object per line with an event name, level, and ISO timestamp. Each request gets a validated `X-Request-ID` from the client or a generated ID; the same ID is returned in the response header and included in application events. Request completion events include the method, route path, status, and duration.

Logs do not include request bodies or query strings. The redaction processor masks exact top-level fields named `password`, `token`, `api_key`, `authorization`, or `secret`; this is only a last-resort safeguard, not permission to log secrets, personal data, or nested request data.

For example, send a request with an ID from Bash:

```bash
curl -i "http://127.0.0.1:8000/devices/RTR-101" \
	-H "X-Request-ID: lab-trace-101"
```

Uvicorn startup and access messages remain in their normal text format; application events are JSON.

## Tests

Run the isolated unit and SQLite repository tests from the project root:

```bash
python -m pytest -q
```

The CRUD demonstration uses a temporary database and does not touch `netpulse.db`:

```bash
python -m examples.sqlite_crud_demo
```

## Hands-on Documentation

- Review guides: [reviews/](reviews)
- Submission screenshots: [screenshots/](screenshots)
- React dashboard: [frontend/](frontend)