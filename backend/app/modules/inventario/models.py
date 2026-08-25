"""Modelos ORM del modulo inventario."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tipo: Mapped[str] = mapped_column(String(32), index=True)
    producto_id: Mapped[str] = mapped_column(String(128), index=True)
    producto_nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    stock_anterior: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    stock_nuevo: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    referencia_tipo: Mapped[str | None] = mapped_column(String(32), nullable=True)
    referencia_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    motivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_id: Mapped[str] = mapped_column(String(128), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
