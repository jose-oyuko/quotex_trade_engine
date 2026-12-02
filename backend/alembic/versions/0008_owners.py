"""owners: every record belongs to a person (decision D-87)

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-02 09:00:00.000000

Everything that exists belongs to the admin: the one account there has been until now. The settings
that are a person's (the engine's on/off, REAL allowed, risk limits...) move from `app_settings` to
the new `user_settings`; `config.*` stays, it is the installation's. Stored logins get an owner too,
and the unique chat of a group becomes unique per person.

A database that holds data but no account (the owner never finished the setup) cannot be given an
owner: the migration stops and says so, before changing anything.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Tables whose rows belong to a person.
OWNED = (
    "groups",
    "signals",
    "chains",
    "trades",
    "risk_events",
    "balance_snapshots",
    "trading_sessions",
    "session_runs",
)
# Per table: (old index, new index, the new one's columns). The new ones start with the owner, so
# the dashboard's and the reports' queries, which now always filter by person, keep their index.
REPLACED_INDEXES: dict[str, tuple[tuple[str, str, list[str]], ...]] = {
    "signals": (
        (
            "ix_signals_status_received_at",
            "ix_signals_user_id_status_received_at",
            ["user_id", "status", "received_at"],
        ),
    ),
    "chains": (
        ("ix_chains_status", "ix_chains_user_id_status", ["user_id", "status"]),
        (
            "ix_chains_account_type_created_at",
            "ix_chains_user_id_account_type_created_at",
            ["user_id", "account_type", "created_at"],
        ),
        (
            "ix_chains_broker_account_type_created_at",
            "ix_chains_user_id_broker_account_type_created_at",
            ["user_id", "broker", "account_type", "created_at"],
        ),
    ),
    "trades": (
        ("ix_trades_status", "ix_trades_user_id_status", ["user_id", "status"]),
        (
            "ix_trades_account_type_settled_at",
            "ix_trades_user_id_account_type_settled_at",
            ["user_id", "account_type", "settled_at"],
        ),
        (
            "ix_trades_account_type_asset",
            "ix_trades_user_id_account_type_asset",
            ["user_id", "account_type", "asset"],
        ),
        (
            "ix_trades_broker_account_type_settled_at",
            "ix_trades_user_id_broker_account_type_settled_at",
            ["user_id", "broker", "account_type", "settled_at"],
        ),
    ),
    "risk_events": (
        (
            "ix_risk_events_occurred_at",
            "ix_risk_events_user_id_occurred_at",
            ["user_id", "occurred_at"],
        ),
    ),
    "balance_snapshots": (
        (
            "ix_balance_snapshots_account_type_taken_at",
            "ix_balance_snapshots_user_id_account_type_taken_at",
            ["user_id", "account_type", "taken_at"],
        ),
        (
            "ix_balance_snapshots_broker_account_type_taken_at",
            "ix_balance_snapshots_user_id_broker_account_type_taken_at",
            ["user_id", "broker", "account_type", "taken_at"],
        ),
    ),
    "session_runs": (
        ("ix_session_runs_state", "ix_session_runs_user_id_state", ["user_id", "state"]),
    ),
}
# `app_settings` keys that stay the installation's.
GLOBAL_PREFIX = "config."


def _first_user(connection: sa.engine.Connection) -> int | None:
    admin = connection.execute(
        sa.text("SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1")
    ).scalar()
    if admin is not None:
        return int(admin)
    anyone = connection.execute(sa.text("SELECT id FROM users ORDER BY id LIMIT 1")).scalar()
    return None if anyone is None else int(anyone)


def _rows_to_give_away(connection: sa.engine.Connection) -> int:
    total = 0
    for table in (*OWNED, "secrets"):
        count = connection.execute(
            sa.text(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - names from OWNED
        ).scalar()
        total += int(count or 0)
    total += int(
        connection.execute(
            sa.text("SELECT COUNT(*) FROM app_settings WHERE key NOT LIKE :p"),
            {"p": GLOBAL_PREFIX + "%"},
        ).scalar()
        or 0
    )
    return total


def upgrade() -> None:
    """Upgrade schema."""
    connection = op.get_bind()
    owner = _first_user(connection)
    if owner is None and _rows_to_give_away(connection):
        raise RuntimeError(
            "This database holds groups, trades or stored logins but no account to own them. "
            "Start the application once and create the owner account (the setup code is in the "
            "log), then run the upgrade again."
        )

    op.create_table(
        "user_settings",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_settings_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "key", name=op.f("pk_user_settings")),
    )
    if owner is not None:
        connection.execute(
            sa.text(
                "INSERT INTO user_settings (user_id, key, value, updated_at) "
                "SELECT :owner, key, value, updated_at FROM app_settings WHERE key NOT LIKE :p"
            ),
            {"owner": owner, "p": GLOBAL_PREFIX + "%"},
        )
        connection.execute(
            sa.text("DELETE FROM app_settings WHERE key NOT LIKE :p"), {"p": GLOBAL_PREFIX + "%"}
        )

    # Stored logins: the primary key becomes (person, name). A new table, then the rows copied.
    op.create_table(
        "secrets_new",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_secrets_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", "name", name=op.f("pk_secrets")),
    )
    if owner is not None:
        connection.execute(
            sa.text(
                "INSERT INTO secrets_new (user_id, name, ciphertext, created_at, updated_at) "
                "SELECT :owner, name, ciphertext, created_at, updated_at FROM secrets"
            ),
            {"owner": owner},
        )
    op.drop_table("secrets")
    op.rename_table("secrets_new", "secrets")

    for table in OWNED:
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
        if owner is not None:
            connection.execute(
                sa.text(f"UPDATE {table} SET user_id = :owner"),  # noqa: S608 - names from OWNED
                {"owner": owner},
            )
        with op.batch_alter_table(table) as batch:
            batch.alter_column("user_id", existing_type=sa.Integer(), nullable=False)
            batch.create_foreign_key(
                op.f(f"fk_{table}_user_id_users"), "users", ["user_id"], ["id"]
            )
            batch.create_index(op.f(f"ix_{table}_user_id"), ["user_id"], unique=False)
            for old, new, columns in REPLACED_INDEXES.get(table, ()):
                batch.drop_index(old)
                batch.create_index(new, columns, unique=False)
            if table == "groups":
                batch.drop_constraint(op.f("uq_groups_telegram_chat_id"), type_="unique")
                batch.create_unique_constraint(
                    "uq_groups_user_chat", ["user_id", "telegram_chat_id"]
                )


def downgrade() -> None:
    """Downgrade schema. Only the first account's data survives: one person's rows go back to being
    the installation's. A database that two people used cannot go back (their chats may collide)."""
    connection = op.get_bind()
    owner = _first_user(connection)

    for table in reversed(OWNED):
        with op.batch_alter_table(table) as batch:
            if table == "groups":
                batch.drop_constraint("uq_groups_user_chat", type_="unique")
                batch.create_unique_constraint(
                    op.f("uq_groups_telegram_chat_id"), ["telegram_chat_id"]
                )
            for old, new, _ in REPLACED_INDEXES.get(table, ()):
                batch.drop_index(new)
                batch.create_index(old, _old_columns(old), unique=False)
            batch.drop_index(op.f(f"ix_{table}_user_id"))
            batch.drop_constraint(op.f(f"fk_{table}_user_id_users"), type_="foreignkey")
            batch.drop_column("user_id")

    op.create_table(
        "secrets_old",
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_secrets")),
    )
    if owner is not None:
        connection.execute(
            sa.text(
                "INSERT INTO secrets_old (name, ciphertext, created_at, updated_at) "
                "SELECT name, ciphertext, created_at, updated_at FROM secrets "
                "WHERE user_id = :owner"
            ),
            {"owner": owner},
        )
    op.drop_table("secrets")
    op.rename_table("secrets_old", "secrets")

    if owner is not None:
        connection.execute(
            sa.text(
                "INSERT INTO app_settings (key, value, updated_at) "
                "SELECT key, value, updated_at FROM user_settings WHERE user_id = :owner"
            ),
            {"owner": owner},
        )
    op.drop_table("user_settings")


def _old_columns(index_name: str) -> list[str]:
    """The columns of an index as they were before this migration."""
    for replaced in REPLACED_INDEXES.values():
        for old, _, columns in replaced:
            if old == index_name:
                return [c for c in columns if c != "user_id"]
    raise KeyError(index_name)
