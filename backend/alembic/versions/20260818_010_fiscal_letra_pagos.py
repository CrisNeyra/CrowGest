"""unique fiscal incluye letra; ids de comprobante en pagos

Revision ID: 20260818_010
Revises: 20260817_009
Create Date: 2026-08-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260818_010"
down_revision = "20260817_009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("uq_comprobante_fiscal", table_name="comprobantes")
    op.create_index(
        "uq_comprobante_fiscal",
        "comprobantes",
        ["punto_venta", "tipo_comprobante", "letra", "numero_fiscal"],
        unique=True,
        postgresql_where=sa.text("numero_fiscal IS NOT NULL"),
        sqlite_where=sa.text("numero_fiscal IS NOT NULL"),
    )
    op.add_column("pagos", sa.Column("comprobante_id", sa.String(length=128), nullable=True))
    op.add_column(
        "pagos", sa.Column("comprobante_proveedor_id", sa.String(length=128), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("pagos", "comprobante_proveedor_id")
    op.drop_column("pagos", "comprobante_id")
    op.drop_index("uq_comprobante_fiscal", table_name="comprobantes")
    op.create_index(
        "uq_comprobante_fiscal",
        "comprobantes",
        ["punto_venta", "tipo_comprobante", "numero_fiscal"],
        unique=True,
        postgresql_where=sa.text("numero_fiscal IS NOT NULL"),
        sqlite_where=sa.text("numero_fiscal IS NOT NULL"),
    )
