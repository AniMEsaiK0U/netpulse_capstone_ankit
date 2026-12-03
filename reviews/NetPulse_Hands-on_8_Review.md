# NetPulse - Capstone Hands-on 8 Review

## Overview

This lab rebuilds the NetPulse device-monitoring scenario as an **independent Django application**, using Django ORM, SQLite, Django Admin, templates and plain CSS. It is not an integration with the existing FastAPI and React application.

The goal is to create a device model and Admin CRUD, build a server-rendered dashboard and filtered inventory, then seed repeatable demo data and verify the results.

**Status:** Implemented in the independent [django](../django) directory. The prompts remain below for reference, followed by the actual validation results and evidence.

## Learning Objectives

- Explain the difference between a Django project and an app.
- Define a device model, apply migrations and use Django Admin CRUD.
- Connect URL routes, views, templates and ORM-backed queries.
- Seed devices repeatedly without overwriting learner records.
- Validate dashboard totals, filters and automated tests.

## Before You Begin

Open the repository's [django](../django) directory as a **separate VS Code workspace** for the Django project. Do not copy or import the earlier FastAPI or React source or its SQLite database. Run the three prompts below in order, completing the verification between stages. The Django project and its `manage.py` belong at that workspace root.

Check Python and create a virtual environment:

```bash
python --version
python -m venv .venv
```

Activate it on Linux or macOS:

```bash
source .venv/bin/activate
```

Or activate it in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Use port `8085` if ports `8000` and `8001` are unavailable; verify the selected port is free before starting the server. Do not commit credentials, the virtual environment or the Django SQLite database.

## Step 1: Django Backend and Admin

Paste the complete prompt below into Copilot Agent Mode in the new workspace. Review the generated model, migrations and Admin configuration before accepting the changes.

```text
NETPULSE CAPSTONE | HANDS-ON 8 | PROMPT 1: DJANGO BACKEND AND ADMIN
Role: Senior Django developer and beginner-level technical trainer.
Create an independent Django implementation of the NetPulse network-monitoring business scenario in this NEW
VS Code workspace. This is the same capstone scenario, but NOT an integration with the earlier FastAPI/React
application.

1. Check Python; create .venv and give Windows PowerShell activation instructions. Install Django and
generate requirements.txt and .gitignore (exclude .venv, db.sqlite3, __pycache__, .env).
2. Create Django project netpulse_django at workspace root (manage.py in root) and app devices. Register the
app. Use the default independent SQLite database.
3. Create Device model: device_id unique CharField(20), device_name CharField(100), device_type choices
Router/Switch/Server, ip_address GenericIPAddressField, status choices Online/Offline default Online,
location CharField(100), created_at auto_now_add. Add readable __str__.
4. Create/apply migrations; run python manage.py check, makemigrations, migrate, makemigrations --check --
dry-run, showmigrations devices.
5. Register Device in Django Admin: list_display device ID/name/type/IP/status/location, search by
ID/name/IP, filter by type/status, ordering by device ID. Use default Django Admin CRUD.
6. Explain interactive python manage.py createsuperuser; do not hardcode credentials or run it
noninteractively.
7. Add Django model/admin tests for defaults, uniqueness, __str__, registration. Run python manage.py test
devices.
8. Create README with setup, Django ORM, migration and admin instructions.
Do not implement frontend, seed data, FastAPI, React, DRF, external APIs or Docker. Do not access any
previous NetPulse database. Report files, commands and test results; STOP.
```

Verify from the new workspace root:

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

The Django **project** holds the site configuration and root URL routing. The `devices` **app** owns the device model, Admin registration and related functionality. Confirm the migration appears as applied and the model has the requested fields and choices.

## Step 2: Verify Django Admin

Create your own superuser interactively. Enter the password directly in the terminal; do not share or commit it.

```bash
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Open `http://127.0.0.1:8085/admin/`, sign in, and confirm Devices appears with Add and Change actions. Check that the device list supports the requested search, filters and ordering. Adding a manual device is optional; any learner record changes the final totals and must be preserved.

## Step 3: Django Dashboard

Paste the complete prompt below into Copilot Agent Mode in the same **new Django workspace**. Preserve the model, migrations, Admin and SQLite data created in Steps 1 and 2.

```text
NETPULSE CAPSTONE | HANDS-ON 8 | PROMPT 2: DJANGO FRONTEND
Continue the existing netpulse_django project from Prompt 1. Preserve Device model, migrations, SQLite and
Django Admin. Local development has been verified on http://127.0.0.1:8085/admin/; use port 8085 if
available.

1. Build Django server-rendered frontend using views, urls, templates and plain CSS only; no React, FastAPI,
REST APIs or frontend frameworks.
2. Configure routes: / overview dashboard, /devices/ inventory, /admin/ existing Django Admin.
3. Create base.html, dashboard.html, device_list.html with Django template inheritance (extends, block, for,
if). Use clean NetPulse enterprise design: navy headings, white cards, pale background, blue accents,
responsive inventory table.
4. Dashboard: dynamic total devices, online, offline and distinct location counts from Django ORM. No
hardcoded numbers.
5. Inventory table: device ID/name/type/IP/status/location/created date. Provide empty state.
6. Server-side GET filtering: search by device name, ID, IP or location; filter device_type and status;
apply/clear filters. Preserve safe query parameters and avoid changing database records.
7. Add Device must link to functional Django Admin device creation page (use URL reversing rather than
hardcoding).
8. Explain MTV request flow: browser -> URL -> view -> model/ORM -> SQLite -> template -> browser.
9. Add tests for dashboard counts, inventory, search, filters and empty state. Run python manage.py check and
python manage.py test.
Do not seed demo records yet; do not change the Device model unless correcting a verified defect. Report
files, routes and test results; STOP.
```

The MTV request flow is: browser -> URL -> view -> model/ORM -> SQLite -> template -> browser. The view requests data through the ORM and passes it to a template for server-side rendering.

## Step 4: Verify the Empty Dashboard

With no manually added device records, open `http://127.0.0.1:8085/` before seeding. Confirm total, online, offline and location counts are all zero. Open `/devices/`, check its empty state, and interact with search, status/type filters, clear filters and Add Device. The Add Device link should lead to the Admin creation page, with login required if not already authenticated.

If learner records already exist, expect their actual counts instead of zero. Do not delete them to reproduce the empty example.

## Step 5: Seed Devices

Paste the complete prompt below into Copilot Agent Mode in the new Django workspace. Keep existing learner data and the superuser intact.

```text
NETPULSE CAPSTONE | HANDS-ON 8 | PROMPT 3: SEED DATA AND FINAL VERIFICATION
Continue the Django project from Prompts 1 and 2. Preserve the model, SQLite database, superuser, templates
and admin.

1. Inspect actual Device fields and choice values; do not assume the schema differs from existing code.
2. Create devices/management/commands/seed_devices.py and required __init__.py files.
3. Implement python manage.py seed_devices with exactly 15 predefined devices: 5 Router, 5 Switch, 5 Server;
locations Chennai, Bengaluru, Hyderabad, Coimbatore, Mumbai; 11 Online and 4 Offline. Use unique device IDs,
valid private IP addresses and meaningful network names.
4. Use get_or_create(device_id=..., defaults=...) to avoid duplicates. Do not overwrite, reset or delete
existing learner records. Print created/existing/current total counts. On a fresh DB the dashboard should
show 15 total, 11 online, 4 offline, 5 locations; with existing records, show actual totals.
5. Demonstrate Django ORM in shell: all(), count(), filter(status=...), filter(device_type=...),
filter(location=...), filter(device_name__icontains=...). Explain basic ORM-to-SQL mapping.
6. Verify admin search/filter and dashboard inventory/search/status/type filters; verify Add Device link.
7. Add isolated Django tests for seed idempotency, preservation of existing records, counts and filters. Run
python manage.py check and python manage.py test. Do not modify real learner data in tests.
8. Update README with seed command, expected counts, ORM, MTV and screenshot checklist.
9. Report files, inserted/existing counts, tests, URLs and limitations. No FastAPI, React, DRF, Docker,
microservices or new features. STOP.
```

`get_or_create` looks up each demo device by its unique ID and applies defaults only on creation. A matching learner record is left unchanged, so pre-existing IDs can make actual counts differ from the fresh-database example.

For ORM practice, start `python manage.py shell` and inspect the actual choice values before using them in filters. `all()` retrieves a queryset, `count()` counts matching rows, `filter(...)` narrows the SQL `WHERE` clause, and `device_name__icontains` performs a case-insensitive substring search.

## Step 6: Final Validation

Run from the new Django workspace:

```bash
python manage.py seed_devices
python manage.py seed_devices
python manage.py check
python manage.py test
```

On a fresh database, expect the first seed to create 15 devices and the second to create zero. The dashboard should show **15 total, 11 online, 4 offline and 5 locations**. With existing records or matching IDs, verify the actual output and database-derived totals instead.

Check inventory search by name, ID, IP and location; status/type filters separately and together; clear filters; Admin search and filters; and the Add Device link. Record test results and any limitations.

## Evidence Checklist

- Django Admin screenshot showing Devices and its Add/Change CRUD controls.
- Dashboard screenshot showing 15 / 11 / 4 / 5 totals on an otherwise empty database, or the actual totals with an explanation of existing records.
- Screenshots of search and status/type filter results, plus evidence that Add Device opens the Admin creation page.
- First and second seed command output showing created, existing and total counts.
- Passing `python manage.py test` output.

Keep screenshots free of passwords and other secrets. The PDF does not require a Git commit or push for this hands-on.

## Results for This Project

- The independent Django 5.2.20 project lives in [django](../django), with its own ignored `.venv` and `db.sqlite3`. No prior database or FastAPI/React code was imported.
- The first seed run reported `Created: 15; existing: 0; current total: 15`; the second reported `Created: 0; existing: 15; current total: 15`. ORM checks returned 11 online, five routers, three Chennai devices and five names containing `router`.
- The empty dashboard showed 0 / 0 / 0 / 0. After seeding, it showed 15 / 11 / 4 / 5. A combined Hyderabad, Router and Offline filter returned Hyderabad-Edge-Router.
- Browser checks submitted those combined filters and cleared them back to 15 rows. At a 390px viewport the page fits the screen and the inventory table scrolls horizontally within its container.
- `manage.py check` passed; `makemigrations --check --dry-run` reported no changes; `showmigrations devices` showed `0001_initial` applied; all 10 Django tests passed. Tests use isolated databases, including an Admin add operation and seed-preservation checks.
- The Admin screenshots show actual Django test-client responses rendered from a disposable database with an unusable-password test account. They are not a live authenticated session. A real superuser must still be created interactively with `python manage.py createsuperuser`; no credentials were created or committed.
- The Add Device link resolves to Django Admin's add page and redirects unauthenticated visitors to login. Django's Admin add operation was verified by an isolated test.

## Captured Evidence

- [Empty dashboard](../screenshots/hands-on-8/dashboard-empty.png), [seeded dashboard](../screenshots/hands-on-8/dashboard.png), [mobile dashboard](../screenshots/hands-on-8/dashboard-mobile.png) and [combined filters](../screenshots/hands-on-8/filters.png).
- [Admin index](../screenshots/hands-on-8/admin-index.png), [Admin add form](../screenshots/hands-on-8/admin-add.png) and [Admin search/filter](../screenshots/hands-on-8/admin-filter.png), rendered from isolated test responses.
- [Seed output](../screenshots/hands-on-8/seed-output.txt) and [test output](../screenshots/hands-on-8/test-output.txt), recorded from the terminal; the [seed screenshot](../screenshots/hands-on-8/seed-output.png) and [test screenshot](../screenshots/hands-on-8/test-output.png) show those transcripts in a browser.