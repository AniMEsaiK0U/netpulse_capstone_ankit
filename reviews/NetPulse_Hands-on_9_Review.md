# NetPulse - Capstone Hands-on 9 Review

## Overview

This incremental capstone secures the existing NetPulse FastAPI, SQLAlchemy, SQLite and React application. It adds password-based login with Argon2, expiring JWT access tokens, Admin/Viewer authorization, a responsive login flow and repeatable demo accounts. The independent Django workspace from Hands-on 8 is out of scope.

**Status:** Backend security, React auth and seeder implementation are complete and tested. Live account seeding and Admin/Viewer browser evidence are pending local demo passwords; do not treat PDF reference values as observed results.

## Learning Objectives

- Assess existing security controls without inventing vulnerabilities.
- Hash passwords using Argon2 and issue expiring JWT access tokens.
- Enforce Admin and Viewer permissions in FastAPI and React.
- Verify request validation, SQL safety, XSS handling, secrets, errors, logging, CORS and security headers.
- Seed demo users idempotently and preserve devices and alerts.

## Before You Begin

Use the same FastAPI + React workspace from Hands-on 7. Do not modify the separate `django/` project. Back up the local SQLite database before schema changes. Never put passwords, signing keys, tokens or hashes in screenshots, Git or chat.

```bash
source .venv/bin/activate
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8001
```

Swagger: `http://127.0.0.1:8001/docs`

React: `http://127.0.0.1:5173`

## Step 1: Assessment and User Model

Review [SECURITY_ASSESSMENT.md](../SECURITY_ASSESSMENT.md). Add the user table and safe schemas without replacing SQLite or changing device/alert data. Do not implement login or seed users in this step.

### Prompt 1

```text
Continue the existing NetPulse FastAPI + React workspace from Hands-on 7, not the separate Django workspace. Inspect app/main.py, app/routes/, app/db/, app/models.py, services, repositories, config, logging, frontend/src/ and tests. Run existing backend tests and frontend build; record actual baseline (reference: 54 tests). Create SECURITY_ASSESSMENT.md classifying authentication, authorization, validation, SQL queries, XSS, error handling, secrets, logging and CORS as confirmed issue, already protected or requires review. Do not invent vulnerabilities. Add UserRow to app/db/models.py with unique indexed username, hashed_password, constrained admin/viewer role, is_active and UTC created_at. Add LoginRequest, UserResponse and TokenResponse in app/schemas.py; never expose password hashes. Use existing Base.metadata.create_all() to add users table without replacing SQLite. Preserve devices and alerts. Add isolated tests for uniqueness and safe schemas. Run tests and frontend build. Update README. Report files, findings, actual counts and results. Do not implement login, seed users or modify React yet. Stop.
```

**Observed Step 1 results:** The baseline was 34 passing tests, not the PDF reference of 54; the frontend build passed. The added focused checks cover unique usernames, safe schemas, and retention of pre-existing device and alert records when `create_all()` adds `users`. The full suite then reported 36 passing tests. See [SECURITY_ASSESSMENT.md](../SECURITY_ASSESSMENT.md) for the initial classifications.

## Step 2: JWT Authentication and Secure Backend

Explain password hashing versus token signing. Demonstrate public health/login, protected reads and Admin-only writes. Reference: 68 tests.

### Prompt 2

```text
Continue Prompt 1. Install PyJWT, pwdlib[argon2] and python-dotenv in the existing virtual environment; update requirements.txt. Extend app/config.py with JWT_SECRET_KEY, HS256, 30-minute expiration and configured CORS origins. Generate a strong random local signing secret if absent; no hardcoded fallback. Ignore .env and use placeholders in .env.example. Reuse UserRow and schemas. Implement app/security.py with Argon2 hash/verify and JWT creation/validation (required sub, iat, exp; fixed expected algorithm, signature and expiration). Handle malformed hashes safely; use dummy hash verification for unknown users. Implement app/auth.py with get_current_user and require_admin; look up active user and current role in the database. Add POST /auth/login and GET /auth/me in app/routes/auth.py. Generic 401 with WWW-Authenticate: Bearer for invalid credentials or tokens; 403 for insufficient permissions. Protect existing data routes; admin-only POST /devices and PATCH /devices/{device_id}/status. Keep health, login and local docs public. Review probe for side effects. Retain parameterized queries, React escaping, safe errors and logging; improve confirmed validation gaps and never expose passwords in errors. Add nosniff, DENY and strict-origin-when-cross-origin headers. Restrict CORS to actual frontend origins and required headers/methods. Test valid/invalid login, missing/expired/tampered token, inactive/deleted users, safe profile, admin writes, viewer read/write restrictions, validation, CORS, headers and redaction using an isolated database. Preserve existing assertions and records. Update README and assessment; report actual tests and route matrix. Do not modify React or seed persistent users yet. Stop.
```

| Operation | Admin | Viewer | No valid token |
| --- | --- | --- | --- |
| Read devices, alerts, analytics | Allowed | Allowed | 401 |
| Register/update device | Allowed | 403 | 401 |

**Observed Step 2 results:** Argon2 hashing, 30-minute HS256 tokens, protected reads, Admin-only writes, active-user rechecks, sanitized validation errors, restricted CORS and security headers are implemented. The full backend suite currently reports 57 passed with one existing Starlette/httpx deprecation warning. The local database was backed up to `/home/anchauh2615/Netpulse-backups/netpulse-20261204T094647-e957ce85.db` before attempted user setup. Current preserved counts are 18 devices, 5 alerts and 0 users.

## Step 3: React Login and Protected Dashboard

Explain in-memory token storage and why refreshing requires login. Successful login depends on seeded accounts.

### Prompt 3

```text
Continue the existing frontend. Inspect App.tsx, API modules, components, styling and Vite proxy. Create a responsive NetPulse LoginPage with navy/blue/cyan branding, username/password, show/hide, loading, accessible labels and generic errors. Create AuthContext/AuthProvider, auth types and a centralized API client. POST login then GET profile using the actual route/proxy prefix. Keep JWT and profile in memory only; never persist tokens or passwords. Attach Bearer token only to the configured backend. Mount the dashboard and initiate protected requests only after authentication. Preserve inventory, alerts, analytics, search and filters. Show username, role and logout. Admin can register devices and change status; Viewer cannot access write controls. The backend remains the security boundary. Verify probe is read-only. On logout clear token, profile and dashboard data; cancel or ignore stale requests. On 401 return to login; on 403 show a permission error without logging out; handle 422 and network errors safely. Avoid unsafe HTML rendering and frontend secrets. Confirm CORS for localhost and 127.0.0.1 on port 5173. Run npm run build and backend tests. Verify unauthenticated flow; successful login remains pending until users exist. Preserve database counts. Update README and assessment. Report actual results and pending browser checks. Stop.
```

**Observed Step 3 results:** The React login flow, in-memory auth context, centralized API client, role-dependent write controls, logout and 401 handling are implemented. `npm run build` and `npm run lint` pass. The login page was checked in headless Chrome at desktop and mobile sizes; images are linked in the evidence section. Successful login, dashboard-role views and logout/refresh browser checks require local demo accounts and remain pending.

## Step 4: Demo Users and Final Verification

Set `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` locally in ignored `.env`; never publish them. Seed twice and verify there are no duplicates. PDF reference: 69 tests, 17 devices, 4 alerts, 2 users.

### Prompt 4

```text
Continue secured NetPulse. Create scripts/seed_users.py using existing UserRow, session and Argon2 helper. Read DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD from ignored local .env; use placeholders in .env.example. Ask learner to set passwords locally, not in chat. Create active admin and viewer accounts with corresponding roles. Require reasonable password length; never log secrets or hashes. Seed twice: first inserts missing users, second skips existing users without overwriting. Verify both logins and safe profiles; verify 401 for missing/invalid token and 403 for viewer writes. Test admin registration and status updates in an isolated database. Review expired/tampered tokens, inactive/deleted users, input validation, SQL parameterization, React escaping, headers, CORS, log redaction and Git secret exclusion. Add focused tests for missing scenarios, including seed idempotency. Run complete pytest suite and npm run build. Preserve original devices and alerts; verify two users. Start or reuse backend port 8001 and frontend 5173. Manually verify admin and viewer login, role controls, logout, refresh and responsive layout if browser automation is unavailable. Capture actual screenshots without passwords, hashes, tokens or secrets. Update README and SECURITY_ASSESSMENT.md with verified controls and pending checks. Report actual results and limitations: local HTTP, no MFA, refresh, revocation, password reset or production rate limiting. Do not install Ruff/Bandit/SonarQube or commit automatically. Stop.
```

Expected local commands:

```bash
python -m scripts.seed_users
python -m pytest -q
cd frontend
npm run build
npm run dev
```

**Observed Step 4 results:** The idempotent seeder passes isolated tests, including password hashing and preservation of existing accounts. A disposable-database run created two users on the first run and skipped both on the second; the screenshot shows usernames, roles and active state without hashes. Running the CLI without local passwords stopped safely and created no users. The local `.env` does not yet exist; set both demo passwords locally before seeding. The actual database counts (18 devices, 5 alerts, 0 users) differ from the PDF reference and must be preserved.

## Step 5: Verify Login and Permissions

Sign in as Admin using the locally configured password and verify dashboard, role, Add Device and status controls. Log out, sign in as Viewer and confirm read-only access. Refresh and verify that login is required again. Use isolated test data for writes. Confirm missing/invalid credentials return 401 and an authenticated Viewer write returns 403. A hidden button is not authorization; FastAPI must reject the request.

## Step 6: Final Validation

```bash
python -m pytest -q
git diff --check
cd frontend
npm run build
cd ..
```

| Check | PDF reference outcome | Actual result |
| --- | --- | --- |
| Backend tests | 69 passed; existing Starlette/httpx warning | 57 passed; one existing warning |
| Frontend build | Successful | Successful |
| Frontend lint | Not specified | Successful |
| Database | 17 devices, 4 alerts, 2 active users | 18 devices, 5 alerts, 0 users before demo seeding |
| Live API | Both logins 200; Viewer write 403; Admin write 201 | Isolated Viewer login returned 200 and write returned 403; live persistent demo logins pending local passwords |
| Browser | Manual verification required | Login captured; Admin/Viewer and logout/refresh pending local passwords |

Known limitations to report if still applicable: local HTTP, no refresh tokens/revocation, MFA, password reset or production rate limiting. HTTPS and deployment secret management remain necessary.

## Evidence Checklist

- Login screen, Admin dashboard and Viewer read-only dashboard.
- 401 and 403 responses.
- Seed idempotency and user roles shown without hashes.
- Passing pytest and successful frontend build.
- Never capture passwords, tokens, hashes or secrets.

Store evidence under `screenshots/hands-on-9/` and link the actual captured files here after verification. Do not fabricate screenshots or claim manual checks that were not performed.

## Captured Evidence

- [Desktop login screen](../screenshots/hands-on-9/login-desktop.png) and [mobile login screen](../screenshots/hands-on-9/login-mobile.png).
- [Unauthenticated 401 response](../screenshots/hands-on-9/unauthenticated-401.png).
- [Isolated Viewer 403 output](../screenshots/hands-on-9/authorization-output.txt) and [screenshot](../screenshots/hands-on-9/authorization-403.png).
- [Isolated user-seed output](../screenshots/hands-on-9/seed-output.txt) and [screenshot](../screenshots/hands-on-9/seed-idempotency.png).
- [Backend test transcript](../screenshots/hands-on-9/pytest-output.txt), [test screenshot](../screenshots/hands-on-9/pytest-transcript.png), [frontend build transcript](../screenshots/hands-on-9/frontend-build-output.txt) and [build screenshot](../screenshots/hands-on-9/frontend-build.png).
- Live Admin/Viewer dashboard, logout/refresh and project-database seed evidence are pending local demo passwords.
