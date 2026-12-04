# Capstone Hands-on 9 Evidence

Store only evidence captured from verified runs. Do not include passwords, tokens, hashes or local `.env` values.

Captured:

- [Desktop login screen](login-desktop.png) and [mobile login screen](login-mobile.png).
- [Unauthenticated 401 response](unauthenticated-401.png).
- [Isolated Viewer 403 transcript](authorization-output.txt) and [screenshot](authorization-403.png).
- [Isolated user-seed idempotency transcript](seed-output.txt) and [screenshot](seed-idempotency.png).
- [Backend test transcript](pytest-output.txt) and [test screenshot](pytest-transcript.png).
- [Frontend build transcript](frontend-build-output.txt) and [build screenshot](frontend-build.png).
- [Frontend lint transcript](frontend-lint-output.txt).

Pending local demo passwords: live Admin and Viewer dashboard captures, the 403 screenshot from the live app, and a seed run against the project database. The isolated 403 and seed checks above use disposable SQLite data. The code refuses persistent seeding until `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` are configured in the ignored `.env` file.
