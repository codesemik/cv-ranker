"""Allow verified API sessions to use existing owner RLS policies.

Revision ID: 0002
Revises: 0001
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("GRANT USAGE ON SCHEMA public TO authenticated")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON jobs, processing_runs, candidates, scores TO authenticated")
    op.execute("GRANT USAGE ON SCHEMA extensions TO authenticated")
    op.execute("GRANT USAGE ON TYPE extensions.vector TO authenticated")


def downgrade() -> None:
    op.execute("REVOKE SELECT, INSERT, UPDATE, DELETE ON jobs, processing_runs, candidates, scores FROM authenticated")
    op.execute("REVOKE USAGE ON SCHEMA extensions FROM authenticated")
    op.execute("REVOKE USAGE ON TYPE extensions.vector FROM authenticated")
    op.execute("REVOKE USAGE ON SCHEMA public FROM authenticated")
