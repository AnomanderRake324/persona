# PERSONA
A local review release for transparent Big Five self-assessment and experimental psychometrics. PERSONA uses public-domain English IPIP-NEO-120 and IPIP-NEO-300 forms. It provides private guest and account workflows, scoring, a report with 30 facets, and PDF and JSON export. The product runs with external AI disabled.

## Start locally
Requirements are Python 3.11–3.14, uv, and Node 24 with npm. Install uv with `python -m pip install uv` if needed. Run the following in two terminals from the repository root.

**Terminal 1**

```powershell
cd backend
uv sync --locked
uv run alembic upgrade head
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --log-config ../infrastructure/logging.json
```

**Terminal 2**

```powershell
cd apps/web
npm ci
npm run dev
```

Open [PERSONA](http://localhost:3000) and use that hostname for browser submissions. [OpenAPI documentation](http://localhost:3000/api/docs) is proxied on the same origin. SQLite is the default for a local review. Set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DB` in the API process for PostgreSQL, and run the same migrations.

## Docker Compose
For local review with PostgreSQL, copy `.env.example` to `.env` and run:

```shell
docker compose config --quiet
docker compose up --build
```

Open `http://localhost:3000`. Stop with `docker compose down` to preserve the database volume. Compose binds the web application to loopback. See SECURITY.md for a remote environment and secret handling. Plain shell startup reads process environment variables. Compose reads the root .env file.

## Verification
Run from the repository root.

```powershell
uv run --project backend python scripts/import_ipip.py --check
cd backend
uv sync --locked --group research
uv run ruff check app tests migrations research_migrations ../research ../scripts
uv run ruff format --check app tests migrations research_migrations ../research ../scripts
uv run mypy app
uv run pytest
cd ../apps/web
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Set TEST_POSTGRES_URL before pytest to exercise migrations and concurrency on a separate disposable PostgreSQL database. Tests use synthetic answers. See the verification record for executed results and environment limits.

## Optional features
- [DeepSeek configuration and consent design](docs/AI.md)
- [Research participation and withdrawal protocol](docs/RESEARCH_PROTOCOL.md)
- [Offline research reproducibility](docs/REPRODUCIBILITY.md)
- [Language availability](docs/LOCALIZATION.md)

For a reviewed opt-in research environment, provision a separate database, configure PERSONA_RESEARCH_DATABASE_URL, and run `uv run alembic -c research-alembic.ini upgrade head` from backend. Set PERSONA_RESEARCH_ENABLED=true to accept new contributions. Existing participants can withdraw while intake is disabled if the separate database stays configured.

## Documentation
- [User guide](docs/USER_GUIDE.md)
- [Architecture](docs/ARCHITECTURE.md) and [API](docs/API.md)
- [Scientific methodology](docs/METHODOLOGY.md) and [instrument registry](docs/INSTRUMENTS.md)
- [Security](SECURITY.md) and [licensing](docs/ATTRIBUTION.md)
- [Phase status](PROGRESS.md), [roadmap](ROADMAP.md), and [manuscript outline](docs/MANUSCRIPT.md)
- [Verification and measurements](docs/VERIFICATION.md)

The research CAT is disabled in the application. Population norms, individual uncertainty bounds, clinical interpretation and consequential decisions are outside the released product.
