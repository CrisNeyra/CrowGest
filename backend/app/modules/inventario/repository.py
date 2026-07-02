"""Acceso a datos del modulo inventario."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.inventario.models import StockMovement


class InventarioRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add_movement(self, movement: StockMovement) -> StockMovement:
        self._db.add(movement)
        return movement

    def list_movements(
        self,
        *,
        producto_id: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
        limit: int = 500,
    ) -> list[StockMovement]:
        stmt = select(StockMovement).order_by(StockMovement.created_at.desc()).limit(limit)
        if producto_id is not None:
            stmt = stmt.where(StockMovement.producto_id == producto_id)
        if desde is not None:
            stmt = stmt.where(StockMovement.created_at >= desde)
        if hasta is not None:
            stmt = stmt.where(StockMovement.created_at <= hasta)
        return list(self._db.scalars(stmt).all())
