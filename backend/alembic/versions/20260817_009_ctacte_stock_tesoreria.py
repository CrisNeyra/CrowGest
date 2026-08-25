"""stock decimal, cuit cliente, ctacte movimientos, tesoreria conciliado

Revision ID: 20260817_009
Revises: 20260817_008
Create Date: 2026-08-17
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260817_009"
down_revision = "20260817_008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("customers", sa.Column("cuit", sa.String(length=13), nullable=True))
    op.add_column("customers", sa.Column("dni", sa.String(length=12), nullable=True))
    op.add_column(
        "movimientos_tesoreria",
        sa.Column("conciliado", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "movimientos_tesoreria",
        sa.Column("anulado", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "ctacte_movimientos",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("parte", sa.String(length=16), nullable=False),
        sa.Column("parte_id", sa.String(length=128), nullable=False),
        sa.Column("delta", sa.Numeric(18, 4), nullable=False),
        sa.Column("saldo_resultante", sa.Numeric(18, 4), nullable=False),
        sa.Column("concepto", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ctacte_movimientos_parte", "ctacte_movimientos", ["parte"])
    op.create_index("ix_ctacte_movimientos_parte_id", "ctacte_movimientos", ["parte_id"])


def downgrade() -> None:
    op.drop_index("ix_ctacte_movimientos_parte_id", table_name="ctacte_movimientos")
    op.drop_index("ix_ctacte_movimientos_parte", table_name="ctacte_movimientos")
    op.drop_table("ctacte_movimientos")
    op.drop_column("movimientos_tesoreria", "anulado")
    op.drop_column("movimientos_tesoreria", "conciliado")
    op.drop_column("customers", "dni")
    op.drop_column("customers", "cuit")
