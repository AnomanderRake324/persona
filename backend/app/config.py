import os
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./persona.db"
    origin: str = "http://localhost:3000"
    secure_cookie: bool = False
    ai_enabled: bool = False
    research_enabled: bool = False
    research_database_url: str | None = None
    environment: str = "development"

    def __post_init__(self) -> None:
        if self.research_enabled and not self.research_database_url:
            raise ValueError("Set PERSONA_RESEARCH_DATABASE_URL before enabling contributions")
        if self.research_database_url == self.database_url:
            raise ValueError("Research and operational data require different databases")
        url = urlsplit(self.origin)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username
            or url.path
            or url.query
            or url.fragment
        ):
            raise ValueError("PERSONA_ORIGIN must be exactly one HTTP(S) origin")
        if self.environment not in {"development", "test", "production"}:
            raise ValueError("Invalid PERSONA_ENV")
        if self.environment == "production":
            password = urlsplit(self.database_url).password
            if (
                url.scheme != "https"
                or not self.secure_cookie
                or not self.database_url.startswith("postgresql")
                or not password
                or len(password) < 20
                or password.casefold().startswith(("persona-local", "changeme", "example"))
            ):
                raise ValueError(
                    "Production requires HTTPS, secure cookies and a non-default PostgreSQL credential"
                )
        if url.hostname not in ("localhost", "127.0.0.1", "::1") and (
            url.scheme != "https" or not self.secure_cookie or not self.database_url.startswith("postgresql")
        ):
            raise ValueError("Non-loopback origin requires HTTPS, secure cookies and PostgreSQL")

    @property
    def cookie_name(self) -> str:
        return "__Host-persona" if self.secure_cookie else "persona"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            os.getenv("DATABASE_URL", cls.database_url),
            os.getenv("PERSONA_ORIGIN", cls.origin),
            os.getenv("PERSONA_SECURE_COOKIE", "").lower() == "true",
            os.getenv("AI_INTERPRETATION_ENABLED", "").lower() == "true",
            os.getenv("PERSONA_RESEARCH_ENABLED", "").lower() == "true",
            os.getenv("PERSONA_RESEARCH_DATABASE_URL") or None,
            os.getenv("PERSONA_ENV", "development"),
        )
