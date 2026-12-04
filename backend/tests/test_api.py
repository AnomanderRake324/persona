import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.main import create_app

ORIGIN = "http://localhost:3000"
PREFIX = "/api/v1"
ROOT = Path(__file__).resolve().parents[1]


def migrate(url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


@pytest.fixture
def application(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    migrate(url, monkeypatch)
    app = create_app(Settings(database_url=url))
    yield app
    app.state.engine.dispose()


@pytest.fixture
def client(application):
    return TestClient(application, headers={"Origin": ORIGIN})


def begin(client, form="ipip-neo-120"):
    assert client.post(PREFIX + "/session").status_code == 200
    body = {"id": str(uuid4()), "instrument": form, "version": "1.0.0"}
    a = client.post(PREFIX + "/assessments", json=body)
    assert a.status_code == 201, a.text
    assert client.post(PREFIX + "/assessments", json=body).json()["id"] == a.json()["id"]
    path = PREFIX + "/assessments/" + body["id"]
    items = client.get(f"{PREFIX}/instruments/{form}/1.0.0").json()["items"]
    return path, items


def finish(client, path, items, value=3):
    body = {"revision": 0, "answers": [{"item_id": item["id"], "value": value} for item in items]}
    assert client.put(path + "/answers", json=body).status_code == 200
    assert client.put(path + "/answers", json=body).json()["revision"] == 1
    response = client.post(path + "/finalize")
    assert response.status_code == 200, response.text
    return response.json()


def test_workflow_export_delete(client):
    path, items = begin(client, "ipip-neo-300")
    assert client.get(path).json()["answers"] == {}
    assert client.post(path + "/finalize").status_code == 409
    outcome = finish(client, path, items)
    assert outcome["total"] == 300 and outcome["domains"]["O"]["normalized_scale_score"] == 50
    assert client.post(path + "/finalize").json() == outcome
    assert client.get(path + "/result").json() == outcome
    export = client.get(path + "/export")
    assert export.headers["Content-Disposition"].startswith("attachment")
    assert export.json()["result"] == outcome and len(export.json()["responses"]) == 300
    body = {"revision": 1, "answers": [{"item_id": items[0]["id"], "value": 1}]}
    assert client.put(path + "/answers", json=body).status_code == 409
    assert client.get(PREFIX + "/assessments").json()[0]["finalized_at"]
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


def test_access_origin_payload_and_contract(application, client):
    path, items = begin(client)
    other = TestClient(application, headers={"Origin": ORIGIN})
    assert other.get(path).status_code == 401
    other.post(PREFIX + "/session")
    for resource in [path, path + "/result", path + "/export"]:
        assert other.get(resource).status_code == 404
    assert other.delete(path).status_code == 404
    assert other.post(path + "/finalize").status_code == 404
    assert client.delete(path, headers={"Origin": "https://unrelated.invalid"}).status_code == 403
    assert client.delete(path, headers={"Origin": ""}).status_code == 403
    key = items[0]["id"]
    for answers in [
        [{"item_id": key, "value": True}],
        [{"item_id": key, "value": "secret"}],
        [{"item_id": key, "value": 3}] * 2,
        [{"item_id": "unknown", "value": 3}],
    ]:
        response = client.put(path + "/answers", json={"revision": 0, "answers": answers})
        assert response.status_code == 422
        assert "secret" not in response.text
    assert client.put(path + "/answers", content=b"x" * 66000).status_code == 413
    assert client.get(path).headers["Cache-Control"] == "no-store"
    openapi = client.get("/api/openapi.json").json()
    assert openapi["paths"][PREFIX + "/assessments/{id}/answers"]["put"]["requestBody"]["required"]
    assert "direction" not in openapi["components"]["schemas"]["Question"]["properties"]


def test_guest_registration_session_rotation_and_account_delete(application, client):
    path, _ = begin(client)
    old = dict(client.cookies)
    creds = {"username": "tester", "password": "a deliberately long test password"}
    registered = client.post(PREFIX + "/account", json=creds)
    assert registered.status_code == 201 and registered.json()["username"] == "tester"
    cookie = registered.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert TestClient(application, cookies=old).get(path).status_code == 401
    assert client.delete(PREFIX + "/session").status_code == 204
    assert client.post(PREFIX + "/session/login", json=creds).status_code == 200
    assert client.get(path).status_code == 200
    assert client.delete(PREFIX + "/profile").status_code == 204
    assert client.get(PREFIX + "/assessments").json() == []


def race(client, path, items):
    def send(i):
        body = {"revision": 0, "answers": [{"item_id": items[i]["id"], "value": 5}]}
        return client.put(path + "/answers", json=body).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(send, range(2))) == [200, 409]
    assert client.get(path).json()["answered"] == 1


def test_concurrent_edits(client):
    race(client, *begin(client))


def test_postgres_migration_and_concurrent_edits(monkeypatch):
    url = os.getenv("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URL to use a disposable PostgreSQL database")
    migrate(url, monkeypatch)
    app = create_app(Settings(database_url=url))
    try:
        with TestClient(app, headers={"Origin": ORIGIN}) as c:
            race(c, *begin(c))
            path, items = begin(c)
            result = finish(c, path, items)
            assert result["total"] == 120
            with app.state.engine.connect() as conn:
                assert conn.scalar(text("select version_num from alembic_version"))
            c.delete(PREFIX + "/profile")
    finally:
        app.state.engine.dispose()
