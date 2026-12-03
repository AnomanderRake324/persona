"""Durable all-worker request and worst-case charge reservations."""

import os
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import Integer, String, and_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from .database import Base


class BudgetUsage(Base):
    __tablename__ = "ai_budget_usage"
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    bucket: Mapped[str] = mapped_column(String(64), primary_key=True)
    calls: Mapped[int] = mapped_column(Integer)
    reserved_microusd: Mapped[int] = mapped_column(Integer)


def setting(name: str, default: int) -> int:
    limit = int(os.environ.get(name, default))
    if not 0 < limit <= 1_000_000_000:
        raise ValueError(f"Invalid budget setting {name}")
    return limit


def reserve_budget(db: Session, owner: str, charge: int) -> None:
    global_limits = (
        setting("PERSONA_AI_DAILY_REQUESTS", 100),
        setting("PERSONA_AI_DAILY_MICROUSD", 2_000_000),
    )
    owner_limits = (setting("PERSONA_AI_OWNER_REQUESTS", 5), setting("PERSONA_AI_OWNER_MICROUSD", 150_000))
    day = datetime.now(UTC).date().isoformat()
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    for bucket, (call_limit, money_limit) in (("global", global_limits), (owner, owner_limits)):
        if charge > money_limit:
            raise HTTPException(429, "Daily interpretation budget exhausted")
        row = insert(BudgetUsage).values(day=day, bucket=bucket, calls=1, reserved_microusd=charge)
        update = row.on_conflict_do_update(
            index_elements=["day", "bucket"],
            set_={
                "calls": BudgetUsage.calls + 1,
                "reserved_microusd": BudgetUsage.reserved_microusd + charge,
            },
            where=and_(BudgetUsage.calls < call_limit, BudgetUsage.reserved_microusd <= money_limit - charge),
        ).returning(BudgetUsage.calls)
        if db.scalar(update) is None:
            raise HTTPException(429, "Daily interpretation budget exhausted")
