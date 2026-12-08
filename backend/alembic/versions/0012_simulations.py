"""simulations beside a session's run (Phase 43, D-92)

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-08 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0012"
down_revision: str | Sequence[str] | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=24)


def upgrade() -> None:
    """Upgrade schema. Every existing session simulates nothing."""
    with op.batch_alter_table("trading_sessions") as batch:
        batch.add_column(sa.Column("simulations", sa.JSON(), server_default="[]", nullable=False))
    opens = _enum("openrule", "window", "breakout")
    state = _enum("runstate", "running", "stopping", "ended")
    strategy = _enum(
        "strategy",
        "no_martingale",
        "martingale",
        "flip_every_loss",
        "two_step_flip",
        "growing_flip",
    )
    end_reason = _enum(
        "runendreason",
        "window_ended",
        "profit_target",
        "loss_limit",
        "max_pairs",
        "stopped",
        "kill_switch",
        "interrupted",
        "engine_stopped",
        "error",
    )
    direction = _enum("direction", "call", "put")
    op.create_table(
        "simulations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("strategy", strategy, nullable=False),
        sa.Column("base_stake", sa.BigInteger(), nullable=False),
        sa.Column("max_steps", sa.Integer(), nullable=False),
        sa.Column("multipliers", sa.JSON(), nullable=False),
        sa.Column("opens", opens, nullable=False),
        sa.Column("state", state, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pairs_opened", sa.Integer(), nullable=False),
        sa.Column("rounds_skipped", sa.Integer(), nullable=False),
        sa.Column("trades", sa.Integer(), nullable=False),
        sa.Column("trades_won", sa.Integer(), nullable=False),
        sa.Column("chains_won", sa.Integer(), nullable=False),
        sa.Column("chains_lost", sa.Integer(), nullable=False),
        sa.Column("chains_cut", sa.Integer(), nullable=False),
        sa.Column("profit", sa.BigInteger(), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_reason", end_reason, nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("checked", sa.Integer(), nullable=False),
        sa.Column("agreed", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_simulations_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["session_runs.id"], name=op.f("fk_simulations_run_id_session_runs")
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["trading_sessions.id"],
            name=op.f("fk_simulations_session_id_trading_sessions"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_simulations")),
    )
    op.create_index(op.f("ix_simulations_user_id"), "simulations", ["user_id"])
    op.create_index(op.f("ix_simulations_run_id"), "simulations", ["run_id"])
    op.create_table(
        "simulation_trades",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("simulation_id", sa.Uuid(), nullable=False),
        sa.Column("pair_no", sa.Integer(), nullable=False),
        sa.Column("origin", direction, nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("direction", direction, nullable=False),
        sa.Column("stake", sa.BigInteger(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("entry", sa.Float(), nullable=False),
        sa.Column("exit", sa.Float(), nullable=False),
        sa.Column("profit", sa.BigInteger(), nullable=False),
        sa.Column("real_timing", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_simulation_trades_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["simulation_id"],
            ["simulations.id"],
            name=op.f("fk_simulation_trades_simulation_id_simulations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_simulation_trades")),
    )
    op.create_index(op.f("ix_simulation_trades_user_id"), "simulation_trades", ["user_id"])
    op.create_index(
        "ix_simulation_trades_simulation_id_started_at",
        "simulation_trades",
        ["simulation_id", "started_at"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("simulation_trades")
    op.drop_table("simulations")
    with op.batch_alter_table("trading_sessions") as batch:
        batch.drop_column("simulations")
