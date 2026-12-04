import os

from dotenv import load_dotenv
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import UserRow
from app.security import hash_password


USERS = (("admin", "admin"), ("viewer", "viewer"))
MIN_PASSWORD_LENGTH = 12


def seed_users(
    session: Session,
    admin_password: str,
    viewer_password: str,
) -> tuple[int, int, int]:
    passwords = {"admin": admin_password, "viewer": viewer_password}
    if any(len(password) < MIN_PASSWORD_LENGTH for password in passwords.values()):
        raise ValueError(
            f"Demo passwords must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    created = 0
    existing = 0
    for username, role in USERS:
        user = session.scalar(select(UserRow).where(UserRow.username == username))
        if user is not None:
            existing += 1
            continue
        session.add(
            UserRow(
                username=username,
                hashed_password=hash_password(passwords[role]),
                role=role,
                is_active=True,
            )
        )
        created += 1

    session.flush()
    total = session.scalar(select(func.count()).select_from(UserRow)) or 0
    return created, existing, total


def main() -> None:
    load_dotenv()
    admin_password = os.getenv("DEMO_ADMIN_PASSWORD")
    viewer_password = os.getenv("DEMO_VIEWER_PASSWORD")
    if not admin_password or not viewer_password:
        raise SystemExit(
            "Set DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD in the ignored local .env file."
        )

    with SessionLocal() as session:
        created, existing, total = seed_users(
            session, admin_password, viewer_password
        )
        session.commit()
    print(f"Created: {created}; existing: {existing}; current total: {total}")


if __name__ == "__main__":
    main()