"""Separate optional research data store. The operational DB has no withdrawal link."""

from typing import Annotated

from fastapi import HTTPException
from pydantic import Field, StrictBool
from sqlalchemy import JSON, String
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .auth import digest
from .schemas import Input

PROTOCOL = "persona-opt-in-v1"
Token = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{43}$")]


class ResearchBase(DeclarativeBase):
    pass


class Contribution(ResearchBase):
    __tablename__ = "contributions"
    withdrawal_digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    protocol: Mapped[str] = mapped_column(String(40))
    instrument: Mapped[str] = mapped_column(String(40))
    instrument_version: Mapped[str] = mapped_column(String(20))
    instrument_sha256: Mapped[str] = mapped_column(String(64))
    item_responses: Mapped[dict] = mapped_column(JSON)


class Withdrawal(Input):
    token: Token


class Consent(Withdrawal):
    consent: StrictBool


def contribute(db: Session, body: Consent, record, responses: dict[str, int]) -> None:
    values = dict(
        protocol=PROTOCOL,
        instrument=record.instrument,
        instrument_version=record.version,
        instrument_sha256=record.instrument_sha256,
        item_responses=responses,
    )
    key = digest(body.token)
    row = db.get(Contribution, key)
    if row is None:
        db.add(Contribution(withdrawal_digest=key, **values))
        try:
            db.commit()
            return
        except IntegrityError:
            db.rollback()
            row = db.get(Contribution, key)
    if row is None or any(getattr(row, name) != value for name, value in values.items()):
        raise HTTPException(409, "Use a fresh withdrawal code for a different contribution")


def withdraw(db: Session, token: str) -> None:
    row = db.get(Contribution, digest(token))
    if row is not None:
        db.delete(row)
        db.commit()
