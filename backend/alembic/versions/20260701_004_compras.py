"""compras: ordenes, remitos compra, comprobantes proveedor

Revision ID: 20260701_004
Revises: 20260701_003
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_004"
down_revision = "20260701_003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ordenes_compra",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("numero", sa.String(length=32), nullable=False),
        sa.Column("proveedor_id", sa.String(length=128), nullable=False),
        sa.Column("proveedor_nombre", sa.String(length=255), nullable=True),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ordenes_compra_numero", "ordenes_compra", ["numero"], unique=True)

    op.create_table(
        "remitos_compra",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("numero", sa.String(length=32), nullable=False),
        sa.Column("orden_id", sa.String(length=128), nullable=False),
        sa.Column("proveedor_id", sa.String(length=128), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_remitos_compra_numero", "remitos_compra", ["numero"], unique=True)

    op.create_table(
        "comprobantes_proveedor",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("numero", sa.String(length=32), nullable=False),
        sa.Column("proveedor_id", sa.String(length=128), nullable=False),
        sa.Column("tipo", sa.String(length=16), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("saldo_pendiente", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("estado", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_comprobantes_proveedor_numero", "comprobantes_proveedor", ["numero"])


def downgrade() -> None:
    op.drop_index("ix_comprobantes_proveedor_numero", table_name="comprobantes_proveedor")
    op.drop_table("comprobantes_proveedor")
    op.drop_index("ix_remitos_compra_numero", table_name="remitos_compra")
    op.drop_table("remitos_compra")
    op.drop_index("ix_ordenes_compra_numero", table_name="ordenes_compra")
    op.drop_table("ordenes_compra")
