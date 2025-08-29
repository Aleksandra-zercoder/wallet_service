"""init schema

Revision ID: 0001_init
Revises:
Create Date: 2024-08-27 00:00:00
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import text, inspect
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def _ensure_enum_exists() -> None:
    """Создаём тип operation_type, если его ещё нет (идемпотентно)."""
    bind = op.get_bind()
    exists = bind.execute(
        text("SELECT 1 FROM pg_type WHERE typname = 'operation_type'")
    ).scalar()
    if not exists:
        bind.execute(text("CREATE TYPE operation_type AS ENUM ('DEPOSIT','WITHDRAW')"))


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)

    # 1) ENUM идемпотентно
    _ensure_enum_exists()

    # 2) Таблица wallets (если ещё нет)
    if not insp.has_table("wallets"):
        op.create_table(
            "wallets",
            sa.Column(
                "id",
                postgresql.UUID(as_uuid=True),
                primary_key=True,
                nullable=False,
            ),
            sa.Column("balance", sa.BigInteger(), nullable=False, server_default="0"),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("now()"),
            ),
        )

    # 3) Таблица operations (если ещё нет)
    if not insp.has_table("operations"):
        # ВАЖНО: не создавать тип при создании таблицы (create_type=False),
        # и ссылаемся на уже существующий тип по имени.
        operation_enum = postgresql.ENUM(
            name="operation_type",
            create_type=False,
        )

        op.create_table(
            "operations",
            sa.Column(
                "id",
                postgresql.UUID(as_uuid=True),
                primary_key=True,
                nullable=False,
            ),
            sa.Column(
                "wallet_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("wallets.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("operation_type", operation_enum, nullable=False),
            sa.Column("amount", sa.BigInteger(), nullable=False),
            sa.Column("idempotency_key", sa.String(length=100), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.UniqueConstraint(
                "wallet_id",
                "idempotency_key",
                name="uq_wallet_id_idempotency_key",
            ),
        )

        op.create_index(
            "ix_operations_wallet_id",
            "operations",
            ["wallet_id"],
            unique=False,
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)

    if insp.has_table("operations"):
        op.drop_index("ix_operations_wallet_id", table_name="operations")
        op.drop_table("operations")

    if insp.has_table("wallets"):
        op.drop_table("wallets")

    # Удаляем enum, только если больше нигде не используется
    still_used = bind.execute(
        text(
            """
            SELECT 1
            FROM pg_attribute a
            JOIN pg_type t ON a.atttypid = t.oid
            WHERE t.typname = 'operation_type'
            LIMIT 1
            """
        )
    ).scalar()
    if not still_used:
        bind.execute(text("DROP TYPE IF EXISTS operation_type"))
