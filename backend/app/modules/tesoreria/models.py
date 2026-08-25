"""Modelos ORM del modulo tesoreria."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class CuentaTesoreria(Base):
    __tablename__ = "cuentas_tesoreria"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(255))
    tipo: Mapped[str] = mapped_column(String(32))
    saldo: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MovimientoTesoreria(Base):
    __tablename__ = "movimientos_tesoreria"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    cuenta_id: Mapped[str] = mapped_column(String(128), index=True)
    tipo: Mapped[str] = mapped_column(String(16))
    monto: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    concepto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    referencia: Mapped[str | None] = mapped_column(String(128), nullable=True)
    conciliado: Mapped[bool] = mapped_column(Boolean, default=False)
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Pago(Base):
    __tablename__ = "pagos"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    cliente_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    proveedor_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    comprobante_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    comprobante_proveedor_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, index=True
    )
    monto: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    metodo: Mapped[str] = mapped_column(String(32))
    concepto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="confirmado")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
