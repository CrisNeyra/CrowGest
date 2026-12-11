"""Modelos ORM del modulo compras."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, DateTime, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.core.db import Base

JsonType = JSON().with_variant(JSONB(), "postgresql")


class OrdenCompra(Base):
    __tablename__ = "ordenes_compra"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    proveedor_id: Mapped[str] = mapped_column(String(128), index=True)
    proveedor_nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="pending")
    neto: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    iva: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RemitoCompra(Base):
    __tablename__ = "remitos_compra"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    orden_id: Mapped[str] = mapped_column(String(128), index=True)
    proveedor_id: Mapped[str] = mapped_column(String(128), index=True)
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    numero_proveedor: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fecha_proveedor: Mapped[str | None] = mapped_column(String(10), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="emitido")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ComprobanteProveedor(Base):
    __tablename__ = "comprobantes_proveedor"
    __table_args__ = (
        UniqueConstraint("proveedor_id", "numero", name="uq_comp_prov_numero"),
    )

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), index=True)
    proveedor_id: Mapped[str] = mapped_column(String(128), index=True)
    tipo: Mapped[str] = mapped_column(String(16), default="FA")
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    saldo_pendiente: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    estado: Mapped[str] = mapped_column(String(24), default="pendiente")
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    fecha_emision: Mapped[str | None] = mapped_column(String(10), nullable=True)
    fecha_vencimiento: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RemitoCompraComprobanteVinculo(Base):
    """Imputación de un remito de compra a un comprobante de proveedor."""

    __tablename__ = "remito_compra_comprobante_vinculos"
    __table_args__ = (
        UniqueConstraint("remito_id", "comprobante_id", name="uq_remito_compra_comp"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    remito_id: Mapped[str] = mapped_column(String(128), index=True)
    comprobante_id: Mapped[str] = mapped_column(String(128), index=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
