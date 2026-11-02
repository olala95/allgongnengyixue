"""Create minimal M00 infrastructure tables. No health, patient, payment or kitchen data.

Revision ID: m00_0001
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "m00_0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("m00_outbox_events",
        sa.Column("event_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("event_type", sa.String(120), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("aggregate_type", sa.String(80), nullable=False),
        sa.Column("aggregate_id", sa.String(100), nullable=False),
        sa.Column("aggregate_version", sa.BigInteger(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("schema_version >= 1", name="schema_version_positive"),
        sa.CheckConstraint("aggregate_version >= 0", name="aggregate_version_nonnegative"),
        sa.CheckConstraint("attempt_count >= 0", name="attempt_count_nonnegative"),
        sa.CheckConstraint("status IN ('PENDING','PUBLISHED','FAILED')", name="status_allowed"),
        sa.UniqueConstraint("aggregate_type", "aggregate_id", "aggregate_version", "event_type", name="uq_m00_outbox_aggregate_event"),
    )
    op.create_index("ix_m00_outbox_pending", "m00_outbox_events", ["status", "created_at"])
    op.create_table("m00_inbox_receipts",
        sa.Column("consumer_name", sa.String(100), primary_key=True),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table("m00_idempotency_records",
        sa.Column("scope", sa.String(80), primary_key=True),
        sa.Column("key", sa.String(120), primary_key=True),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("state IN ('STARTED','COMPLETED','FAILED')", name="state_allowed"),
    )

def downgrade() -> None:
    # DESTRUCTIVE: only in throwaway local/test databases. Do not automate rollback.
    op.drop_table("m00_idempotency_records")
    op.drop_table("m00_inbox_receipts")
    op.drop_index("ix_m00_outbox_pending", table_name="m00_outbox_events")
    op.drop_table("m00_outbox_events")
