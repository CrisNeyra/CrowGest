"""indice unico de numeracion fiscal por PV y tipo

Revision ID: 20260817_008
Revises: 20260701_007
Create Date: 2026-08-17
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260817_008"
down_revision = "20260701_007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "uq_comprobante_fiscal",
        "comprobantes",
        ["punto_venta", "tipo_comprobante", "numero_fiscal"],
        unique=True,
        postgresql_where=sa.text("numero_fiscal IS NOT NULL"),
        sqlite_where=sa.text("numero_fiscal IS NOT NULL"),
    )
    op.create_index(
        "uq_comp_prov_numero",
        "comprobantes_proveedor",
        ["proveedor_id", "numero"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_comp_prov_numero", table_name="comprobantes_proveedor")
    op.drop_index("uq_comprobante_fiscal", table_name="comprobantes")
