"""Remito de compra: datos del remito del proveedor.

Revision ID: 20261210_014
Revises: 20260824_013
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261210_014"
down_revision = "20260824_013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "remitos_compra", sa.Column("numero_proveedor", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "remitos_compra", sa.Column("fecha_proveedor", sa.String(length=10), nullable=True)
    )
    op.add_column("remitos_compra", sa.Column("observaciones", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("remitos_compra", "observaciones")
    op.drop_column("remitos_compra", "fecha_proveedor")
    op.drop_column("remitos_compra", "numero_proveedor")
