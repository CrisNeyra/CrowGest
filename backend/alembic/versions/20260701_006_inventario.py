"""inventario: stock_movements kardex

Revision ID: 20260701_006
Revises: 20260701_005
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_006"
down_revision = "20260701_005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tipo", sa.String(length=32), nullable=False),
        sa.Column("producto_id", sa.String(length=128), nullable=False),
        sa.Column("producto_nombre", sa.String(length=255), nullable=True),
        sa.Column("cantidad", sa.Numeric(18, 4), nullable=False),
        sa.Column("stock_anterior", sa.Integer(), nullable=False),
        sa.Column("stock_nuevo", sa.Integer(), nullable=False),
        sa.Column("referencia_tipo", sa.String(length=32), nullable=True),
        sa.Column("referencia_id", sa.String(length=128), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stock_movements_tipo", "stock_movements", ["tipo"])
    op.create_index("ix_stock_movements_producto_id", "stock_movements", ["producto_id"])
    op.create_index("ix_stock_movements_referencia_id", "stock_movements", ["referencia_id"])
    op.create_index("ix_stock_movements_user_id", "stock_movements", ["user_id"])
    op.create_index("ix_stock_movements_created_at", "stock_movements", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_stock_movements_created_at", table_name="stock_movements")
    op.drop_index("ix_stock_movements_user_id", table_name="stock_movements")
    op.drop_index("ix_stock_movements_referencia_id", table_name="stock_movements")
    op.drop_index("ix_stock_movements_producto_id", table_name="stock_movements")
    op.drop_index("ix_stock_movements_tipo", table_name="stock_movements")
    op.drop_table("stock_movements")
