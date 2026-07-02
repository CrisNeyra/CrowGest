"""ventas operativas: presupuestos, pedidos

Revision ID: 20260701_003
Revises: 20260701_002
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_003"
down_revision = "20260701_002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "presupuestos",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("numero", sa.String(length=32), nullable=False),
        sa.Column("cliente_id", sa.String(length=128), nullable=False),
        sa.Column("cliente_nombre", sa.String(length=255), nullable=True),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_presupuestos_numero", "presupuestos", ["numero"], unique=True)
    op.create_index("ix_presupuestos_cliente_id", "presupuestos", ["cliente_id"])

    op.create_table(
        "pedidos",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("numero", sa.String(length=32), nullable=False),
        sa.Column("cliente_id", sa.String(length=128), nullable=False),
        sa.Column("cliente_nombre", sa.String(length=255), nullable=True),
        sa.Column("presupuesto_id", sa.String(length=128), nullable=True),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pedidos_numero", "pedidos", ["numero"], unique=True)
    op.create_index("ix_pedidos_cliente_id", "pedidos", ["cliente_id"])
    op.create_index("ix_pedidos_estado", "pedidos", ["estado"])


def downgrade() -> None:
    op.drop_index("ix_pedidos_estado", table_name="pedidos")
    op.drop_index("ix_pedidos_cliente_id", table_name="pedidos")
    op.drop_index("ix_pedidos_numero", table_name="pedidos")
    op.drop_table("pedidos")
    op.drop_index("ix_presupuestos_cliente_id", table_name="presupuestos")
    op.drop_index("ix_presupuestos_numero", table_name="presupuestos")
    op.drop_table("presupuestos")
