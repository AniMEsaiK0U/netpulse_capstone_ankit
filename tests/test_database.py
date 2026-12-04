from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import database
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow, UserRow


class StubSession:
    def __init__(self) -> None:
        self.commit_count = 0
        self.rollback_count = 0
        self.close_count = 0

    def commit(self) -> None:
        self.commit_count += 1

    def rollback(self) -> None:
        self.rollback_count += 1

    def close(self) -> None:
        self.close_count += 1


def test_get_session_commits_once_and_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    session = StubSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)
    dependency = database.get_session()

    assert next(dependency) is session
    with pytest.raises(StopIteration):
        next(dependency)

    assert session.commit_count == 1
    assert session.rollback_count == 0
    assert session.close_count == 1


def test_get_session_rolls_back_and_closes_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = StubSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)
    dependency = database.get_session()
    next(dependency)

    with pytest.raises(RuntimeError, match="request failed"):
        dependency.throw(RuntimeError("request failed"))

    assert session.commit_count == 0
    assert session.rollback_count == 1
    assert session.close_count == 1


def test_user_username_is_unique_and_existing_tables_are_preserved(
    tmp_path,
) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'users.db'}")
    try:
        DeviceRow.__table__.create(bind=engine)
        AlertRow.__table__.create(bind=engine)
        with Session(engine) as session:
            session.add(
                DeviceRow(
                    device_id="RTR-101",
                    name="Branch Router",
                    device_type="router",
                    ip_address="192.168.10.1",
                    status="online",
                )
            )
            session.add(
                AlertRow(
                    alert_id=1,
                    device_id="RTR-101",
                    message="Existing alert",
                    timestamp=datetime(2026, 12, 4, tzinfo=timezone.utc),
                )
            )
            session.commit()

        Base.metadata.create_all(bind=engine)
        assert {"devices", "alerts", "users"}.issubset(
            set(inspect(engine).get_table_names())
        )

        with Session(engine) as session:
            assert session.get(DeviceRow, "RTR-101") is not None
            assert session.get(AlertRow, 1) is not None
            session.add(UserRow(username="operator", hashed_password="hash-one"))
            session.commit()
            session.add(UserRow(username="operator", hashed_password="hash-two"))
            with pytest.raises(IntegrityError):
                session.commit()
    finally:
        engine.dispose()


def test_user_role_constraint_and_utc_defaults(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'user-role.db'}")
    try:
        Base.metadata.create_all(bind=engine)
        with Session(engine) as session:
            user = UserRow(username="default-user", hashed_password="hash")
            session.add(user)
            session.flush()
            assert user.role == "viewer"
            assert user.is_active is True
            assert user.created_at.tzinfo == timezone.utc

            session.add(
                UserRow(
                    username="invalid-role",
                    hashed_password="hash",
                    role="owner",
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
    finally:
        engine.dispose()