import secrets

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from test_api import ORIGIN, PREFIX, ROOT, begin, finish, migrate

from app.ai import Generation, Narrative, Usage
from app.config import Settings
from app.main import create_app


def test_consent_and_optional_storage(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'operational.db'}"
    research_url = f"sqlite:///{tmp_path / 'separate.db'}"
    migrate(url, monkeypatch)
    monkeypatch.setenv("PERSONA_RESEARCH_DATABASE_URL", research_url)
    command.upgrade(Config(str(ROOT / "research-alembic.ini")), "head")

    class MockProvider:
        calls = 0

        def generate(self, **kwargs):
            self.calls += 1
            assert set(kwargs) == {"locale", "intent", "scores", "previous"}
            assert set(kwargs["scores"]) == set("OCEAN")
            assert kwargs["previous"] is None
            note = Narrative.model_validate(
                {
                    "observations": [{"text": "Consider how you explore ideas.", "evidence": ["O"]}],
                    "questions": ["When do you enjoy discovery?"],
                }
            )
            return Generation(
                note,
                Usage(prompt_cache_hit_tokens=0, prompt_cache_miss_tokens=17, completion_tokens=28),
                "mock",
                None,
            )

    provider = MockProvider()
    app = create_app(
        Settings(
            database_url=url, research_database_url=research_url, research_enabled=True, ai_enabled=True
        ),
        provider,
    )
    c = TestClient(app, headers={"Origin": ORIGIN})
    path, items = begin(c)
    snapshot = finish(c, path, items)
    assert c.post(path + "/ai", json={"consent": False}).status_code == 403 and provider.calls == 0
    assert (
        c.post(path + "/ai", json={"consent": True, "free_text": "irrelevant"}).status_code == 422
        and provider.calls == 0
    )
    response = c.post(path + "/ai", json={"consent": True})
    assert response.status_code == 200 and provider.calls == 1
    assert c.get(path + "/ai").json() == response.json()
    autonomous = TestClient(app, headers={"Origin": ORIGIN})
    autonomous.post(PREFIX + "/session")
    assert autonomous.delete(path + "/ai").status_code == 404
    assert c.delete(path + "/ai").status_code == 204 and c.get(path + "/ai").json() is None
    assert c.get(path + "/result").json() == snapshot
    assert c.get(path + "/pdf").content.startswith(b"%PDF-")
    assert autonomous.get(path + "/pdf").status_code == 404

    with app.state.engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(text("UPDATE assessments SET result = '{}'"))
    token = secrets.token_urlsafe(32)
    assert c.post(path + "/research", json={"consent": False, "token": token}).status_code == 403
    for _ in range(2):
        assert c.post(path + "/research", json={"consent": True, "token": token}).status_code == 204
    from app.database import connect

    engine = connect(research_url)
    with engine.connect() as connection:
        assert connection.scalar(text("select count(*) from contributions")) == 1
    assert c.delete(PREFIX + "/profile").status_code == 204
    for _ in range(2):
        assert autonomous.post(PREFIX + "/research/withdraw", json={"token": token}).status_code == 204
    with engine.connect() as connection:
        assert connection.scalar(text("select count(*) from contributions")) == 0
    engine.dispose()
    app.state.engine.dispose()
