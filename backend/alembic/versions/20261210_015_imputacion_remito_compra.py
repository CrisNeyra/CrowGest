"""Vinculo entre remito de compra y comprobante de proveedor.

Revision ID: 20261210_015
Revises: 20261210_014
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261210_015"
down_revision = "20261210_014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "remito_compra_comprobante_vinculos",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("remito_id", sa.String(length=128), nullable=False),
        sa.Column("comprobante_id", sa.String(length=128), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("remito_id", "comprobante_id", name="uq_remito_compra_comp"),
    )
    op.create_index(
        "ix_remito_compra_comp_remito",
        "remito_compra_comprobante_vinculos",
        ["remito_id"],
    )
    op.create_index(
        "ix_remito_compra_comp_comprobante",
        "remito_compra_comprobante_vinculos",
        ["comprobante_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_remito_compra_comp_comprobante",
        table_name="remito_compra_comprobante_vinculos",
    )
    op.drop_index(
        "ix_remito_compra_comp_remito",
        table_name="remito_compra_comprobante_vinculos",
    )
    op.drop_table("remito_compra_comprobante_vinculos")
