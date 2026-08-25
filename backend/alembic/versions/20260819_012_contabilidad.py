"""plan de cuentas, periodos y asientos de partida doble

Revision ID: 20260819_012
Revises: 20260818_011
Create Date: 2026-08-19
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260819_012"
down_revision = "20260818_011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "periodos_contables",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("nombre", sa.String(64), nullable=False),
        sa.Column("anio", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_periodos_contables_nombre", "periodos_contables", ["nombre"], unique=True)
    op.create_table(
        "cuentas_contables",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("codigo", sa.String(32), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("tipo", sa.String(32), nullable=False),
        sa.Column("imputable", sa.Boolean(), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_cuentas_contables_codigo", "cuentas_contables", ["codigo"], unique=True)
    op.create_table(
        "asientos",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("numero", sa.String(32), nullable=False),
        sa.Column("fecha", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("concepto", sa.String(255), nullable=False),
        sa.Column("origen_tipo", sa.String(32), nullable=True),
        sa.Column("origen_id", sa.String(128), nullable=True),
        sa.Column("es_estorno", sa.Boolean(), nullable=False),
        sa.Column("asiento_origen_id", sa.String(128), sa.ForeignKey("asientos.id"), nullable=True),
        sa.Column("periodo_id", sa.String(128), sa.ForeignKey("periodos_contables.id"), nullable=False),
        sa.Column("created_by", sa.String(128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_asientos_numero", "asientos", ["numero"], unique=True)
    op.create_index("ix_asientos_origen", "asientos", ["origen_tipo", "origen_id"])
    op.create_table(
        "asiento_lineas",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("asiento_id", sa.String(128), sa.ForeignKey("asientos.id"), nullable=False),
        sa.Column("cuenta_id", sa.String(128), sa.ForeignKey("cuentas_contables.id"), nullable=False),
        sa.Column("detalle", sa.Text(), nullable=True),
        sa.Column("debe", sa.Numeric(18, 4), nullable=False),
        sa.Column("haber", sa.Numeric(18, 4), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
    )
    op.create_index("ix_asiento_lineas_asiento_id", "asiento_lineas", ["asiento_id"])
    op.create_index("ix_asiento_lineas_cuenta_id", "asiento_lineas", ["cuenta_id"])


def downgrade() -> None:
    op.drop_index("ix_asiento_lineas_cuenta_id", table_name="asiento_lineas")
    op.drop_index("ix_asiento_lineas_asiento_id", table_name="asiento_lineas")
    op.drop_table("asiento_lineas")
    op.drop_index("ix_asientos_origen", table_name="asientos")
    op.drop_index("ix_asientos_numero", table_name="asientos")
    op.drop_table("asientos")
    op.drop_index("ix_cuentas_contables_codigo", table_name="cuentas_contables")
    op.drop_table("cuentas_contables")
    op.drop_index("ix_periodos_contables_nombre", table_name="periodos_contables")
    op.drop_table("periodos_contables")
