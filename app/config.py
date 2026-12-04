import os
import secrets

from dotenv import load_dotenv


load_dotenv()

_configured_secret = os.getenv("JWT_SECRET_KEY")
if _configured_secret and (
    len(_configured_secret.encode("utf-8")) < 32
    or _configured_secret.startswith("replace-with-")
):
    raise ValueError("JWT_SECRET_KEY must be a strong, non-placeholder value")

JWT_SECRET_KEY = _configured_secret or secrets.token_urlsafe(48)
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_MINUTES = 30
CORS_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
)