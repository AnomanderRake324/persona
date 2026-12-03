"""Remove expired sessions and optionally old anonymous workspaces."""

import argparse
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, exists, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from .ai_budget import BudgetUsage
from .config import Settings
from .database import LoginSession, Owner, connect, utcnow


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anonymous-days", type=int)
    args = parser.parse_args()
    if args.anonymous_days is not None and args.anonymous_days < 30:
        parser.error("Anonymous retention must cover the 30-day guest session")
    engine = connect(Settings.from_env().database_url)
    with Session(engine) as db:
        removed = db.execute(delete(LoginSession).where(LoginSession.expires_at <= utcnow()))
        if isinstance(removed, CursorResult):
            print(f"Expired sessions removed: {removed.rowcount}")
        if args.anonymous_days is not None:
            cutoff = (datetime.now(UTC) - timedelta(days=args.anonymous_days)).isoformat()
            result = db.execute(
                delete(Owner).where(
                    Owner.username.is_(None),
                    Owner.created_at < cutoff,
                    ~exists(select(1).where(LoginSession.owner_id == Owner.id)),
                )
            )
            if isinstance(result, CursorResult):
                print(f"Expired guest workspaces removed: {result.rowcount}")
        budget_cutoff = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()
        db.execute(delete(BudgetUsage).where(BudgetUsage.day < budget_cutoff))
        db.commit()


if __name__ == "__main__":
    main()
