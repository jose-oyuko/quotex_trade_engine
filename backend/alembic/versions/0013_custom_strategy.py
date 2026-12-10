"""a custom strategy and saved patterns (Phase 45, D-93)

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-10 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema. Existing rows have no pattern: every strategy before this one needs none."""
    with op.batch_alter_table("group_settings") as batch:
        batch.add_column(sa.Column("custom_pattern", sa.JSON(), nullable=True))
    with op.batch_alter_table("chains") as batch:
        batch.add_column(sa.Column("custom_pattern", sa.JSON(), nullable=True))
    with op.batch_alter_table("simulations") as batch:
        batch.add_column(sa.Column("custom_pattern", sa.JSON(), nullable=True))
    op.create_table(
        "strategy_patterns",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("pattern", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_strategy_patterns_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_strategy_patterns")),
        sa.UniqueConstraint("user_id", "name", name="uq_strategy_patterns_user_name"),
    )
    op.create_index(op.f("ix_strategy_patterns_user_id"), "strategy_patterns", ["user_id"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_strategy_patterns_user_id"), table_name="strategy_patterns")
    op.drop_table("strategy_patterns")
    with op.batch_alter_table("simulations") as batch:
        batch.drop_column("custom_pattern")
    with op.batch_alter_table("chains") as batch:
        batch.drop_column("custom_pattern")
    with op.batch_alter_table("group_settings") as batch:
        batch.drop_column("custom_pattern")
