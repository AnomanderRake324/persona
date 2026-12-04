FROM python:3.13-slim-bookworm
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/
WORKDIR /opt/persona/backend
ENV UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/opt/persona/backend/.venv/bin:$PATH"
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/app app
COPY backend/alembic.ini backend/research-alembic.ini ./
COPY backend/migrations migrations
COPY backend/research_migrations research_migrations
COPY datasets/original ../datasets/original
COPY datasets/translated ../datasets/translated
COPY research/results/v02 ../research/results/v02
COPY apps/web/public/assets/characters/portraits ../apps/web/public/assets/characters/portraits
ENV PYTHONPATH=/opt/persona
COPY infrastructure/logging.json ../infrastructure/logging.json
RUN useradd --uid 10001 --create-home persona
USER 10001
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log --log-config ../infrastructure/logging.json"]
