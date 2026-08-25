"""Movimientos de cuenta corriente."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class CtaCteMovimiento(Base):
    __tablename__ = "ctacte_movimientos"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    parte: Mapped[str] = mapped_column(String(16), index=True)
    parte_id: Mapped[str] = mapped_column(String(128), index=True)
    delta: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    saldo_resultante: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    concepto: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
