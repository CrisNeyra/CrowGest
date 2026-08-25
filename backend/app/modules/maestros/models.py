"""Modelos ORM del modulo maestros."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from typing import Any

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.core.db import Base

JsonType = JSON().with_variant(JSONB(), "postgresql")


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    cuit: Mapped[str | None] = mapped_column(String(13), nullable=True, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(64), nullable=True)
    direccion: Mapped[str | None] = mapped_column(Text, nullable=True)
    dni: Mapped[str | None] = mapped_column(String(12), nullable=True)
    saldo: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    codigo: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    categoria: Mapped[str | None] = mapped_column(String(128), nullable=True)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    precio: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    costo: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    stock: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    stock_minimo: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    cuit: Mapped[str | None] = mapped_column(String(13), nullable=True, unique=True, index=True)
    contacto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(64), nullable=True)
    direccion: Mapped[str | None] = mapped_column(Text, nullable=True)
    banco: Mapped[str | None] = mapped_column(String(128), nullable=True)
    cbu: Mapped[str | None] = mapped_column(String(22), nullable=True)
    alias_cbu: Mapped[str | None] = mapped_column(String(64), nullable=True)
    titular_cuenta: Mapped[str | None] = mapped_column(String(255), nullable=True)
    saldo: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Vendedor(Base):
    __tablename__ = "vendedores"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(64), nullable=True)
    comision_porcentaje: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), default=Decimal("0")
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class CondicionVenta(Base):
    __tablename__ = "condiciones_venta"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    dias_pago: Mapped[int] = mapped_column(Integer, default=0)
    recargo_porcentaje: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), default=Decimal("0")
    )
    descuento_porcentaje: Mapped[Decimal] = mapped_column(
        Numeric(8, 4), default=Decimal("0")
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TipoComprobante(Base):
    __tablename__ = "tipos_comprobante"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    codigo: Mapped[str] = mapped_column(String(16), index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    letra: Mapped[str] = mapped_column(String(1), default="B")
    afip_codigo: Mapped[str | None] = mapped_column(String(8), nullable=True)
    mueve_stock: Mapped[bool] = mapped_column(Boolean, default=False)
    mueve_cta_cte: Mapped[bool] = mapped_column(Boolean, default=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Bonificacion(Base):
    __tablename__ = "bonificaciones"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255), index=True)
    tipo: Mapped[str] = mapped_column(String(24), default="porcentaje")
    valor: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    aplica_a: Mapped[str] = mapped_column(String(24), default="general")
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ImportacionBancaria(Base):
    __tablename__ = "importaciones_bancarias"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    cuenta_id: Mapped[str] = mapped_column(String(128), index=True)
    cuenta_nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    total_filas: Mapped[int] = mapped_column(Integer, default=0)
    conciliadas: Mapped[int] = mapped_column(Integer, default=0)
    rows: Mapped[list[dict[str, Any]] | None] = mapped_column(JsonType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class VentaMostrador(Base):
    __tablename__ = "ventas_mostrador"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    cliente_id: Mapped[str] = mapped_column(String(128), index=True)
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    pedido_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    remito_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="completada")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

