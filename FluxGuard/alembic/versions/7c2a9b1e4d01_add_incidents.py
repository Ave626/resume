"""add incidents

Revision ID: 7c2a9b1e4d01
Revises: 3a418424f455
Create Date: 2026-12-16 18:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c2a9b1e4d01"
down_revision: Union[str, Sequence[str], None] = "3a418424f455"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "incidents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("rule_id", sa.Uuid(), nullable=True),
        sa.Column("client_ip", sa.String(length=45), nullable=False),
        sa.Column("path", sa.String(length=512), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("incident_type", sa.String(length=32), nullable=False),
        sa.Column("event_count", sa.Integer(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rule_id"], ["rules.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_incidents_project_id"),
        "incidents",
        ["project_id"],
        unique=False,
    )
    op.create_index(
        "ix_incidents_project_status_last_seen",
        "incidents",
        ["project_id", "status", "last_seen_at"],
        unique=False,
    )
    op.create_index(
        "ix_incidents_active_lookup",
        "incidents",
        ["project_id", "client_ip", "path", "incident_type"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_incidents_active_lookup", table_name="incidents")
    op.drop_index("ix_incidents_project_status_last_seen", table_name="incidents")
    op.drop_index(op.f("ix_incidents_project_id"), table_name="incidents")
    op.drop_table("incidents")
