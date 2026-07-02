"""Modelos operativos de ventas: presupuestos y pedidos."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import DateTime, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.core.db import Base

JsonType = JSON().with_variant(JSONB(), "postgresql")


class Presupuesto(Base):
    __tablename__ = "presupuestos"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    cliente_id: Mapped[str] = mapped_column(String(128), index=True)
    cliente_nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="vigente")
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JsonType, nullable=True)
    pedido_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Pedido(Base):
    __tablename__ = "pedidos"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    cliente_id: Mapped[str] = mapped_column(String(128), index=True)
    cliente_nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    presupuesto_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    presupuesto_numero: Mapped[str | None] = mapped_column(String(32), nullable=True)
    remito_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    estado: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    total: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    items: Mapped[list[dict[str, Any]]] = mapped_column(JsonType)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JsonType, nullable=True)
    fecha_autorizacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
