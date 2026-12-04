# Local setup and verification

Requirements are Python 3.11–3.14, uv, and Node.js 24 with npm. Install uv with `python -m pip install uv` if needed. Follow the [two-terminal quick start](../README.md#quick-start). The browser sends submissions from `http://localhost:3000`. The proxied OpenAPI UI is at `http://localhost:3000/api/docs`.

SQLite is the default for local review. For PostgreSQL, set `DATABASE_URL` in the API process to a SQLAlchemy PostgreSQL URL using the psycopg driver, then run the same migrations. See [deployment and recovery](DEPLOYMENT-V02.md) for database permissions and TLS.

## Docker Compose

For loopback review with PostgreSQL, copy the root `.env.example` file to `.env` in the repository root. Run from the repository root.

```sh
docker compose config --quiet
docker compose up --build
```

Open `http://localhost:3000`. Stop with `docker compose down` to preserve the database volume. Compose reads the root `.env` file. Plain shell startup reads process environment variables.

## Verification

Run from the repository root.

```sh
uv sync --project backend --locked --group research
uv run --project backend --locked --group research python scripts/import_ipip.py --check
uv run --project backend --locked --group research python scripts/prepare_translations.py --check
uv run --project backend --locked --group research python scripts/prepare_assets.py --check
cd backend
uv run --locked --group research ruff check app tests migrations research_migrations ../research ../scripts
uv run --locked --group research ruff format --check app tests migrations research_migrations ../research ../scripts
uv run --locked --group research mypy app
uv run --locked --group research pytest
cd ../apps/web
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Set `TEST_POSTGRES_URL` before pytest to exercise migrations and concurrency on a separate disposable PostgreSQL database. Browser tests use synthetic responses. See [recorded verification](VERIFICATION-V02.md) for the executed environments.

## Optional services

See [DeepSeek configuration](AI-V02.md) and [research participation and withdrawal](RESEARCH_PROTOCOL.md). For a reviewed opt-in research environment, provision separate storage, set `PERSONA_RESEARCH_DATABASE_URL`, and run `uv run alembic -c research-alembic.ini upgrade head` from `backend`. Set `PERSONA_RESEARCH_ENABLED=true` to accept new contributions. Existing participants can withdraw while intake is disabled if the separate database stays configured.
