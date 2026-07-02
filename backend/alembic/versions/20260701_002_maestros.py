"""maestros: customers, products, suppliers

Revision ID: 20260701_002
Revises: 20260520_001
Create Date: 2026-07-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260701_002"
down_revision = "20260520_001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("telefono", sa.String(length=64), nullable=True),
        sa.Column("direccion", sa.Text(), nullable=True),
        sa.Column("saldo", sa.Numeric(18, 4), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_customers_nombre", "customers", ["nombre"])

    op.create_table(
        "products",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("codigo", sa.String(length=64), nullable=True),
        sa.Column("categoria", sa.String(length=128), nullable=True),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("precio", sa.Numeric(18, 4), nullable=False),
        sa.Column("costo", sa.Numeric(18, 4), nullable=False),
        sa.Column("stock", sa.Integer(), nullable=False),
        sa.Column("stock_minimo", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_products_nombre", "products", ["nombre"])
    op.create_index("ix_products_codigo", "products", ["codigo"])

    op.create_table(
        "suppliers",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("nombre", sa.String(length=255), nullable=False),
        sa.Column("contacto", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("telefono", sa.String(length=64), nullable=True),
        sa.Column("direccion", sa.Text(), nullable=True),
        sa.Column("saldo", sa.Numeric(18, 4), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_suppliers_nombre", "suppliers", ["nombre"])


def downgrade() -> None:
    op.drop_index("ix_suppliers_nombre", table_name="suppliers")
    op.drop_table("suppliers")
    op.drop_index("ix_products_codigo", table_name="products")
    op.drop_index("ix_products_nombre", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_customers_nombre", table_name="customers")
    op.drop_table("customers")
