"""initial schema: jobs, processing_runs, candidates, scores + pgvector + RLS

Revision ID: 0001
Revises:
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ["jobs", "processing_runs", "candidates", "scores"]


def uuid_pk():
    return sa.Column("id", pg.UUID(as_uuid=True), primary_key=True,
                     server_default=sa.text("gen_random_uuid()"))


def owner():
    return sa.Column("owner_id", pg.UUID(as_uuid=True), nullable=False)


def ts(name="created_at"):
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.execute("create extension if not exists vector with schema extensions")

    op.create_table(
        "jobs", uuid_pk(), owner(),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("criteria", pg.JSONB, server_default=sa.text("'[]'::jsonb"), nullable=False),
        ts(),
    )
    op.create_table(
        "processing_runs", uuid_pk(), owner(),
        sa.Column("job_id", pg.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.Text, server_default="pending", nullable=False),
        sa.Column("total", sa.Integer, server_default="0", nullable=False),
        sa.Column("completed", sa.Integer, server_default="0", nullable=False),
        sa.Column("failed", sa.Integer, server_default="0", nullable=False),
        ts(),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "candidates", uuid_pk(), owner(),
        sa.Column("job_id", pg.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("run_id", pg.UUID(as_uuid=True), sa.ForeignKey("processing_runs.id", ondelete="SET NULL")),
        sa.Column("file_path", sa.Text, nullable=False),
        sa.Column("original_filename", sa.Text, nullable=False),
        sa.Column("status", sa.Text, server_default="uploaded", nullable=False),
        sa.Column("error", sa.Text),
        sa.Column("raw_text", sa.Text),
        sa.Column("masked_text", sa.Text),
        sa.Column("structured_data", pg.JSONB),
        ts(),
    )
    # Vektör tipi şema-nitelikli yazıldı: search_path'e bağımlı olmasın
    op.execute("alter table candidates add column embedding extensions.vector(768)")
    op.execute(
        "create index ix_candidates_embedding on candidates "
        "using hnsw (embedding extensions.vector_cosine_ops)"
    )
    op.create_table(
        "scores", uuid_pk(), owner(),
        sa.Column("candidate_id", pg.UUID(as_uuid=True), sa.ForeignKey("candidates.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("job_id", pg.UUID(as_uuid=True), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("criterion_scores", pg.JSONB, nullable=False),
        sa.Column("total_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("rationale", sa.Text),
        sa.Column("model", sa.Text),
        ts(),
    )

    for col, table in [("owner_id", t) for t in TABLES]:
        op.create_index(f"ix_{table}_owner_id", table, [col])
    op.create_index("ix_processing_runs_job_id", "processing_runs", ["job_id"])
    op.create_index("ix_candidates_job_id", "candidates", ["job_id"])
    op.create_index("ix_candidates_run_id", "candidates", ["run_id"])
    op.create_index("ix_candidates_status", "candidates", ["status"])
    op.create_index("ix_scores_job_id", "scores", ["job_id"])
    op.create_index("ix_scores_total_score", "scores", ["total_score"])

    # RLS: her İK uzmanı yalnızca kendi satırlarını görür.
    # Backend postgres rolüyle bağlandığı için RLS'i atlar; kuralı kodda owner_id ile de uygulayacağız.
    for t in TABLES:
        op.execute(f"alter table {t} enable row level security")
        op.execute(
            f"create policy {t}_owner_all on {t} for all to authenticated "
            f"using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()))"
        )


def downgrade() -> None:
    for t in reversed(TABLES):
        op.drop_table(t)
    op.execute("drop extension if exists vector")
