"""maestros comerciales, importaciones bancarias y ventas mostrador

Revision ID: 20260818_011
Revises: 20260818_010
Create Date: 2026-08-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260818_011"
down_revision = "20260818_010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vendedores",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("telefono", sa.String(64), nullable=True),
        sa.Column("comision_porcentaje", sa.Numeric(8, 4), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "condiciones_venta",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("dias_pago", sa.Integer(), nullable=False),
        sa.Column("recargo_porcentaje", sa.Numeric(8, 4), nullable=False),
        sa.Column("descuento_porcentaje", sa.Numeric(8, 4), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "tipos_comprobante",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("codigo", sa.String(16), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("letra", sa.String(1), nullable=False),
        sa.Column("afip_codigo", sa.String(8), nullable=True),
        sa.Column("mueve_stock", sa.Boolean(), nullable=False),
        sa.Column("mueve_cta_cte", sa.Boolean(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "bonificaciones",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("tipo", sa.String(24), nullable=False),
        sa.Column("valor", sa.Numeric(18, 4), nullable=False),
        sa.Column("aplica_a", sa.String(24), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "importaciones_bancarias",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("cuenta_id", sa.String(128), nullable=False),
        sa.Column("cuenta_nombre", sa.String(255), nullable=True),
        sa.Column("file_name", sa.String(255), nullable=True),
        sa.Column("total_filas", sa.Integer(), nullable=False),
        sa.Column("conciliadas", sa.Integer(), nullable=False),
        sa.Column("rows", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "ventas_mostrador",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("numero", sa.String(32), nullable=False),
        sa.Column("cliente_id", sa.String(128), nullable=False),
        sa.Column("total", sa.Numeric(18, 4), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("pedido_id", sa.String(128), nullable=True),
        sa.Column("remito_id", sa.String(128), nullable=True),
        sa.Column("estado", sa.String(24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_ventas_mostrador_numero", "ventas_mostrador", ["numero"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_ventas_mostrador_numero", table_name="ventas_mostrador")
    op.drop_table("ventas_mostrador")
    op.drop_table("importaciones_bancarias")
    op.drop_table("bonificaciones")
    op.drop_table("tipos_comprobante")
    op.drop_table("condiciones_venta")
    op.drop_table("vendedores")
