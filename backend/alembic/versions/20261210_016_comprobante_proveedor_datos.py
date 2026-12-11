"""Datos editables del comprobante de proveedor.

Revision ID: 20261210_016
Revises: 20261210_015
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261210_016"
down_revision = "20261210_015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("comprobantes_proveedor", sa.Column("observaciones", sa.Text(), nullable=True))
    op.add_column(
        "comprobantes_proveedor", sa.Column("fecha_emision", sa.String(length=10), nullable=True)
    )
    op.add_column(
        "comprobantes_proveedor",
        sa.Column("fecha_vencimiento", sa.String(length=10), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("comprobantes_proveedor", "fecha_vencimiento")
    op.drop_column("comprobantes_proveedor", "fecha_emision")
    op.drop_column("comprobantes_proveedor", "observaciones")
