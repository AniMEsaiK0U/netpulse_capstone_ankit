# Security Assessment

Scope: the FastAPI application, its SQLAlchemy/SQLite persistence, request logging, and the existing React dashboard in this workspace. The separate Django project is not assessed here. This is a code-based assessment, not a penetration test or deployment review.

| Area | Classification | Evidence and limits |
| --- | --- | --- |
| Authentication | Already protected | `POST /auth/login` verifies Argon2 hashes and issues 30-minute HS256 tokens with required `sub`, `iat` and `exp` claims. Protected requests re-check the user and active state in SQLite; unknown usernames perform dummy hash verification. Rate limiting is not implemented. |
| Authorization | Already protected | All device, alert and analytics routes require a bearer token. Only the current database role `admin` may register devices or update status; `viewer` is read-only. The server enforces this independently of React controls. |
| Validation | Already protected | Pydantic rejects extra fields; login username/password lengths, device type/status/IP and list pagination are constrained. A custom 422 handler omits raw input values. Request body size and constraints on every device text field still need deployment review. |
| SQL queries | Already protected | Repository and analytics queries use SQLAlchemy expression constructs and bound values; no hand-built SQL interpolation was found in the inspected application paths. |
| XSS | Already protected | The React dashboard renders API-provided values through JSX text/attributes and does not use `dangerouslySetInnerHTML`. This does not assess future HTML rendering or third-party content. |
| Error handling | Already protected | Invalid credentials/tokens return a generic 401 with `WWW-Authenticate: Bearer`; insufficient role returns 403; known device errors return 404/409; unexpected errors return generic 500. Validation responses omit submitted input values. |
| Secrets | Requires review | `.env` is ignored, `.env.example` contains placeholders, and an absent signing key is generated randomly rather than hardcoded. A stable strong key must be configured locally; production secret storage, rotation and deployment configuration require review. |
| Logging | Already protected | Request bodies and query strings are not logged; credentials are not logged; request IDs are validated; the processor redacts exact top-level sensitive field names. Redaction is not recursive and must not be treated as permission to log sensitive data. |
| CORS | Already protected | Middleware allows only configured origins, required methods and headers; local defaults are `localhost:5173` and `127.0.0.1:5173`, with credentials disabled. Set and verify the exact production frontend origins before deployment. |

## Test Baseline

Before these changes, `python -m pytest -q` reported **34 passed**. The requested reference of 54 tests does not match the test suite present in this workspace. The baseline frontend command, `cd frontend && npm run build`, completed successfully.

This document records observed implementation behavior only. The app is a local HTTP learning project, not production-ready: configure HTTPS and deployment secret management, and assess rate limiting, refresh/revocation, MFA, password reset, request-size limits and operational monitoring before exposing it to untrusted networks.