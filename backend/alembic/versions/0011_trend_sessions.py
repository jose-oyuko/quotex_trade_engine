"""trend sessions: pairs only after a breakout (Phase 32, D-90)

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-07 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0011"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema. Every existing session keeps opening all through its window."""
    with op.batch_alter_table("trading_sessions") as batch:
        batch.add_column(
            sa.Column(
                "opens",
                sa.Enum("window", "breakout", name="openrule", native_enum=False, length=24),
                server_default="window",
                nullable=False,
            )
        )
        batch.add_column(sa.Column("market", sa.JSON(), server_default="{}", nullable=False))
        batch.add_column(sa.Column("trend_max_candles", sa.Integer(), nullable=True))
    # the usual limit for the sessions that exist (a database default would also replace the
    # "no limit" of a session saved later)
    op.execute("UPDATE trading_sessions SET trend_max_candles = 20")


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("trading_sessions") as batch:
        batch.drop_column("trend_max_candles")
        batch.drop_column("market")
        batch.drop_column("opens")
