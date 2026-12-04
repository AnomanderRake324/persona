from alembic import context

from app.config import Settings
from app.database import connect
from app.research_storage import ResearchBase

url = Settings.from_env().research_database_url
if not url:
    raise RuntimeError("A separate PERSONA_RESEARCH_DATABASE_URL is required")

if context.is_offline_mode():
    context.configure(url=url, target_metadata=ResearchBase.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with connect(url).connect() as connection:
        context.configure(connection=connection, target_metadata=ResearchBase.metadata)
        with context.begin_transaction():
            context.run_migrations()
