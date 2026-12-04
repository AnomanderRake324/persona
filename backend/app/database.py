from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, String, create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


def new_id() -> str:
    return str(uuid4())


def utcnow() -> str:
    return datetime.now(UTC).isoformat(timespec="microseconds")


class Base(DeclarativeBase):
    pass


class Owner(Base):
    __tablename__ = "owners"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    username: Mapped[str | None] = mapped_column(String(32), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[str] = mapped_column(String(32), default=utcnow)
    __table_args__ = (
        CheckConstraint(
            "(username IS NULL AND password_hash IS NULL) OR "
            "(username IS NOT NULL AND password_hash IS NOT NULL)",
            name="valid_account",
        ),
    )


class LoginSession(Base):
    __tablename__ = "sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owners.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[str] = mapped_column(String(32), index=True)


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    owner_id: Mapped[str] = mapped_column(ForeignKey("owners.id", ondelete="CASCADE"))
    instrument: Mapped[str] = mapped_column(String(40))
    version: Mapped[str] = mapped_column(String(20))
    instrument_sha256: Mapped[str] = mapped_column(String(64))
    language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    adaptation_sha256: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[str] = mapped_column(String(32), default=utcnow)
    finalized_at: Mapped[str | None] = mapped_column(String(32))
    revision: Mapped[int] = mapped_column(default=0)
    result: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    __table_args__ = (
        Index("ix_assessments_owner_created", "owner_id", "created_at", "id"),
        CheckConstraint(
            "(finalized_at IS NULL AND result IS NULL) OR (finalized_at IS NOT NULL AND result IS NOT NULL)",
            name="valid_finalization",
        ),
    )


class Answer(Base):
    __tablename__ = "answers"
    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), primary_key=True
    )
    item_id: Mapped[str] = mapped_column(String(48), primary_key=True)
    value: Mapped[int]
    elapsed_ms: Mapped[int | None]
    __table_args__ = (
        CheckConstraint("value BETWEEN 1 AND 5", name="answer_range"),
        CheckConstraint("elapsed_ms IS NULL OR elapsed_ms BETWEEN 0 AND 600000", name="timing_range"),
    )


def connect(url: str) -> Engine:
    if url.startswith("sqlite"):
        kwargs: dict[str, Any] = {"connect_args": {"check_same_thread": False, "timeout": 8}}
    else:
        kwargs = {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 5, "pool_timeout": 5}
    engine = create_engine(url, **kwargs)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def sqlite_setup(connection, _):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def transactions(engine: Engine, *, write: bool) -> Generator[Session, None, None]:
    with Session(engine, expire_on_commit=False) as db:
        if write and engine.dialect.name == "sqlite":
            db.execute(text("BEGIN IMMEDIATE"))
        yield db
