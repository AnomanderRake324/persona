"""Protect finalized scientific fields at database level."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.execute("""
CREATE FUNCTION persona_protect_result() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.finalized_at IS NOT NULL AND (
        NEW.finalized_at IS DISTINCT FROM OLD.finalized_at OR
        NEW.instrument IS DISTINCT FROM OLD.instrument OR
        NEW.version IS DISTINCT FROM OLD.version OR
        NEW.instrument_sha256 IS DISTINCT FROM OLD.instrument_sha256 OR
        NEW.result::jsonb IS DISTINCT FROM OLD.result::jsonb
    ) THEN
        RAISE EXCEPTION 'Finalized scientific record is immutable';
    END IF;
    RETURN NEW;
END;
$$
""")
        op.execute(
            "CREATE TRIGGER persona_immutable_result BEFORE UPDATE ON assessments "
            "FOR EACH ROW EXECUTE FUNCTION persona_protect_result()"
        )
    else:
        op.execute("""
CREATE TRIGGER persona_immutable_result
BEFORE UPDATE OF result, finalized_at, instrument, version, instrument_sha256 ON assessments
FOR EACH ROW WHEN OLD.finalized_at IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'Finalized scientific record is immutable'); END
""")


def downgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.execute("DROP TRIGGER persona_immutable_result ON assessments")
        op.execute("DROP FUNCTION persona_protect_result()")
    else:
        op.execute("DROP TRIGGER persona_immutable_result")
