"""tesoreria: cuentas, movimientos, pagos

Revision ID: 20260701_005
Revises: 20260701_004
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_005"
down_revision = "20260701_004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cuentas_tesoreria",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("tipo", sa.String(length=32), nullable=False),
        sa.Column("saldo", sa.Numeric(18, 4), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "movimientos_tesoreria",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("cuenta_id", sa.String(length=128), nullable=False),
        sa.Column("tipo", sa.String(length=16), nullable=False),
        sa.Column("monto", sa.Numeric(18, 4), nullable=False),
        sa.Column("concepto", sa.String(length=255), nullable=True),
        sa.Column("referencia", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_movimientos_tesoreria_cuenta_id", "movimientos_tesoreria", ["cuenta_id"])

    op.create_table(
        "pagos",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("cliente_id", sa.String(length=128), nullable=True),
        sa.Column("proveedor_id", sa.String(length=128), nullable=True),
        sa.Column("monto", sa.Numeric(18, 4), nullable=False),
        sa.Column("metodo", sa.String(length=32), nullable=False),
        sa.Column("concepto", sa.String(length=255), nullable=True),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("pagos")
    op.drop_index("ix_movimientos_tesoreria_cuenta_id", table_name="movimientos_tesoreria")
    op.drop_table("movimientos_tesoreria")
    op.drop_table("cuentas_tesoreria")
