"""ventas operativas: metadata y campos de workflow

Revision ID: 20260701_007
Revises: 20260701_006
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_007"
down_revision = "20260701_006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("presupuestos", sa.Column("metadata", sa.JSON(), nullable=True))
    op.add_column("presupuestos", sa.Column("pedido_id", sa.String(length=128), nullable=True))

    op.add_column("pedidos", sa.Column("metadata", sa.JSON(), nullable=True))
    op.add_column("pedidos", sa.Column("presupuesto_numero", sa.String(length=32), nullable=True))
    op.add_column("pedidos", sa.Column("remito_id", sa.String(length=128), nullable=True))
    op.add_column(
        "pedidos",
        sa.Column("fecha_autorizacion", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("pedidos", "fecha_autorizacion")
    op.drop_column("pedidos", "remito_id")
    op.drop_column("pedidos", "presupuesto_numero")
    op.drop_column("pedidos", "metadata")
    op.drop_column("presupuestos", "pedido_id")
    op.drop_column("presupuestos", "metadata")
