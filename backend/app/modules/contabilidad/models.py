"""Modelos ORM del modulo contabilidad (partida doble)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class PeriodoContable(Base):
    __tablename__ = "periodos_contables"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(64), unique=True)
    anio: Mapped[int] = mapped_column()
    estado: Mapped[str] = mapped_column(String(16), default="abierto")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CuentaContable(Base):
    __tablename__ = "cuentas_contables"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    codigo: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(255))
    tipo: Mapped[str] = mapped_column(String(32), index=True)
    imputable: Mapped[bool] = mapped_column(Boolean, default=True)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Asiento(Base):
    __tablename__ = "asientos"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    concepto: Mapped[str] = mapped_column(String(255))
    origen_tipo: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    origen_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    es_estorno: Mapped[bool] = mapped_column(Boolean, default=False)
    asiento_origen_id: Mapped[str | None] = mapped_column(
        ForeignKey("asientos.id"), nullable=True
    )
    periodo_id: Mapped[str] = mapped_column(ForeignKey("periodos_contables.id"), index=True)
    created_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lineas: Mapped[list[AsientoLinea]] = relationship(
        back_populates="asiento",
        cascade="all, delete-orphan",
        order_by="AsientoLinea.orden",
    )


class AsientoLinea(Base):
    __tablename__ = "asiento_lineas"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    asiento_id: Mapped[str] = mapped_column(ForeignKey("asientos.id"), index=True)
    cuenta_id: Mapped[str] = mapped_column(ForeignKey("cuentas_contables.id"), index=True)
    detalle: Mapped[str | None] = mapped_column(Text, nullable=True)
    debe: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    haber: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    orden: Mapped[int] = mapped_column(default=0)

    asiento: Mapped[Asiento] = relationship(back_populates="lineas")
    cuenta: Mapped[CuentaContable] = relationship()
