import re
import secrets
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from threading import Lock
from time import monotonic

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .database import LoginSession, Owner, utcnow

SESSION_TTL = 30 * 86400
HASHER = PasswordHasher(time_cost=3, memory_cost=19456, parallelism=1)
DUMMY = HASHER.hash(secrets.token_hex(24))
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


def digest(value: str) -> str:
    return sha256(value.encode("ascii")).hexdigest()


def current_owner(db: Session, request: Request, settings: Settings, *, lock: bool = False) -> Owner | None:
    token = request.cookies.get(settings.cookie_name, "")
    if not TOKEN.fullmatch(token):
        return None
    statement = (
        select(Owner)
        .join(LoginSession)
        .where(LoginSession.token_hash == digest(token), LoginSession.expires_at > utcnow())
    )
    if lock:
        owner = db.scalar(statement)
        if owner is None:
            return None
        db.scalar(select(Owner).where(Owner.id == owner.id).with_for_update())
        # Refresh against the current session once other account changes commit.
        statement = statement.execution_options(populate_existing=True)
    return db.scalar(statement)


def issue(db: Session, response: Response, owner: Owner, settings: Settings) -> None:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(seconds=SESSION_TTL)
    db.add(LoginSession(token_hash=digest(token), owner_id=owner.id, expires_at=expires.isoformat()))
    db.commit()
    response.set_cookie(
        settings.cookie_name,
        token,
        max_age=SESSION_TTL,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="strict",
        path="/",
    )


def revoke(db: Session, request: Request, settings: Settings) -> None:
    token = request.cookies.get(settings.cookie_name, "")
    if TOKEN.fullmatch(token) and (session := db.get(LoginSession, digest(token))):
        db.delete(session)


def verify_password(stored: str | None, password: str) -> bool:
    try:
        return HASHER.verify(stored or DUMMY, password) and stored is not None
    except VerifyMismatchError:
        return False


class RateLimits:
    """Bounded in-process fixed-window limits. Use one worker or an ingress limit."""

    def __init__(self) -> None:
        self.buckets: OrderedDict[tuple[str, str], tuple[float, int]] = OrderedDict()
        self.lock = Lock()

    def check(self, category: str, key: str, limit: int, seconds: int) -> None:
        now = monotonic()
        bucket = category, key
        with self.lock:
            end, count = self.buckets.get(bucket, (now + seconds, 0))
            if now >= end:
                end, count = now + seconds, 0
            if count >= limit:
                raise HTTPException(
                    429, "Too many requests", headers={"Retry-After": str(max(1, int(end - now)))}
                )
            self.buckets[bucket] = end, count + 1
            self.buckets.move_to_end(bucket)
            if len(self.buckets) > 8192:
                self.buckets.popitem(last=False)
