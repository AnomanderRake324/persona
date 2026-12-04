from alembic import context

from app.ai_storage import SavedNarrative
from app.config import Settings
from app.database import connect
from app.psychometrics.instrument import registry

url = Settings.from_env().database_url
registry()

if context.is_offline_mode():
    context.configure(url=url, target_metadata=SavedNarrative.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with connect(url).connect() as connection:
        context.configure(connection=connection, target_metadata=SavedNarrative.metadata)
        with context.begin_transaction():
            context.run_migrations()
