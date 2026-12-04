from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow
from app.security import verify_password
from scripts.seed_users import seed_users


@pytest.fixture
def user_session(tmp_path) -> Iterator[Session]:
    engine = create_engine(f"sqlite:///{tmp_path / 'seed-users.db'}")
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_seed_users_is_idempotent_and_stores_argon2_hashes(user_session) -> None:
    first = seed_users(
        user_session,
        "local-admin-password-1",
        "local-viewer-password-1",
    )
    user_session.commit()
    second = seed_users(
        user_session,
        "different-admin-password-2",
        "different-viewer-password-2",
    )

    assert first == (2, 0, 2)
    assert second == (0, 2, 2)
    admin = user_session.scalar(select(UserRow).where(UserRow.username == "admin"))
    viewer = user_session.scalar(select(UserRow).where(UserRow.username == "viewer"))
    assert admin is not None and admin.role == "admin" and admin.is_active
    assert viewer is not None and viewer.role == "viewer" and viewer.is_active
    assert admin.hashed_password.startswith("$argon2")
    assert verify_password("local-admin-password-1", admin.hashed_password)
    assert not verify_password("different-admin-password-2", admin.hashed_password)


def test_seed_users_preserves_existing_account(user_session) -> None:
    existing_hash = "$argon2id$existing-test-hash"
    user_session.add(
        UserRow(
            username="admin",
            hashed_password=existing_hash,
            role="viewer",
            is_active=False,
        )
    )
    user_session.commit()

    result = seed_users(
        user_session,
        "local-admin-password-1",
        "local-viewer-password-1",
    )
    admin = user_session.scalar(select(UserRow).where(UserRow.username == "admin"))

    assert result == (1, 1, 2)
    assert admin is not None
    assert admin.hashed_password == existing_hash
    assert admin.role == "viewer"
    assert admin.is_active is False


def test_seed_users_rejects_short_passwords_without_inserting(user_session) -> None:
    with pytest.raises(ValueError, match="at least 12 characters"):
        seed_users(user_session, "short", "local-viewer-password-1")

    assert user_session.scalars(select(UserRow)).all() == []