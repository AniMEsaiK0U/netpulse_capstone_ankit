# NetPulse Django

An independent Django 5.2 implementation of the NetPulse device-monitoring scenario. This project uses its own SQLite database and does not import the earlier FastAPI or React application.

## Setup

Run these commands from this directory. Python 3.10 or later is required by Django 5.2.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1`. Create the superuser interactively and enter the password directly in the terminal. The project does not create one automatically.

Open the dashboard at `http://127.0.0.1:8085/`, inventory at `/devices/`, and Django Admin at `/admin/`. The Add device link opens the Admin creation page and requires an authenticated staff user with permission to add devices.

This is a local development configuration, not a production deployment. Set `DJANGO_SECRET_KEY` in the environment to keep sessions valid across server restarts. When it is absent, a new random key is generated for each process, so restarting the server logs users out. Never commit a key or credentials. `DEBUG` is enabled for local development; follow Django's deployment checklist before any production use.

## Devices and Seed Data

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The seed command uses `get_or_create` on device ID and never updates existing records. It prints created, existing and total counts. A fresh database has 15 devices: five each of Router, Switch and Server; 11 Online and four Offline; five locations. Existing records or IDs can change these results. The local `db.sqlite3` is ignored by Git.

## ORM and MTV

The Django project provides settings and root URLs; the `devices` app owns the model, views, templates and Admin configuration. Requests follow browser -> URL -> view -> ORM -> SQLite -> template -> browser. The ORM turns queryset operations into SQL; for example, `filter` supplies `WHERE` conditions and `count` performs a count query.

Try these in `python manage.py shell`:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.filter(device_type=Device.DeviceType.ROUTER)
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

## Checks and Evidence

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

Capture the dashboard totals, Admin Devices Add/Change controls and add form, search and status/type filters, seed output from both runs, and test results. Screenshots in the parent repository's `screenshots/hands-on-8` directory document the completed lab. Admin screenshots use a disposable test database and an unusable-password test account, not the live database.