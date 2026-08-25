"""maestros fiscal + bancarios + secuencias de documentos

Revision ID: 20260824_008
Revises: 20260701_007
Create Date: 2026-08-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260824_008"
down_revision = "20260701_007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("customers", sa.Column("cuit", sa.String(length=13), nullable=True))
    op.create_index("ix_customers_cuit", "customers", ["cuit"], unique=True)

    op.add_column("suppliers", sa.Column("cuit", sa.String(length=13), nullable=True))
    op.create_index("ix_suppliers_cuit", "suppliers", ["cuit"], unique=True)
    op.add_column("suppliers", sa.Column("banco", sa.String(length=128), nullable=True))
    op.add_column("suppliers", sa.Column("cbu", sa.String(length=22), nullable=True))
    op.add_column("suppliers", sa.Column("alias_cbu", sa.String(length=64), nullable=True))
    op.add_column("suppliers", sa.Column("titular_cuenta", sa.String(length=255), nullable=True))

    op.create_table(
        "document_sequences",
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("last_value", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("kind"),
    )

    op.add_column("ordenes_compra", sa.Column("neto", sa.Numeric(18, 4), nullable=True))
    op.add_column("ordenes_compra", sa.Column("iva", sa.Numeric(18, 4), nullable=True))

    op.add_column("remitos", sa.Column("pedido_ids", sa.JSON(), nullable=True))
    op.add_column("remitos", sa.Column("fecha_emision", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("remitos", "fecha_emision")
    op.drop_column("remitos", "pedido_ids")
    op.drop_column("ordenes_compra", "iva")
    op.drop_column("ordenes_compra", "neto")
    op.drop_table("document_sequences")
    op.drop_column("suppliers", "titular_cuenta")
    op.drop_column("suppliers", "alias_cbu")
    op.drop_column("suppliers", "cbu")
    op.drop_column("suppliers", "banco")
    op.drop_index("ix_suppliers_cuit", table_name="suppliers")
    op.drop_column("suppliers", "cuit")
    op.drop_index("ix_customers_cuit", table_name="customers")
    op.drop_column("customers", "cuit")
