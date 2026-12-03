"""telegram bot: where to write to a person, and which address a link was made for (Phase 37, D-88)

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-04 09:00:00.000000

All the new columns are optional and empty: nobody is connected to the bot yet, and existing links
(none of which can be opened in the bot) have no address.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True))
        batch.add_column(
            sa.Column("telegram_blocked_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch.create_unique_constraint(op.f("uq_users_telegram_chat_id"), ["telegram_chat_id"])
    with op.batch_alter_table("account_links") as batch:
        batch.add_column(sa.Column("origin", sa.String(length=255), nullable=True))
        batch.add_column(sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True))
        batch.add_column(sa.Column("telegram_name", sa.String(length=64), nullable=True))


def downgrade() -> None:
    """Downgrade schema. Who was connected to the bot is forgotten; the accounts stay."""
    with op.batch_alter_table("account_links") as batch:
        batch.drop_column("telegram_name")
        batch.drop_column("telegram_chat_id")
        batch.drop_column("origin")
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint(op.f("uq_users_telegram_chat_id"), type_="unique")
        batch.drop_column("telegram_blocked_at")
        batch.drop_column("telegram_chat_id")
