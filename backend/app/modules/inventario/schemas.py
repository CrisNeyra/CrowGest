"""Esquemas Pydantic del modulo inventario."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AjusteStockSchema(BaseModel):
    producto_id: str
    cantidad: Decimal = Field(description="Delta: positivo entrada, negativo salida")
    motivo: str = Field(min_length=1, max_length=500)


class StockMovementReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tipo: str
    producto_id: str
    producto_nombre: str | None
    cantidad: Decimal
    stock_anterior: Decimal
    stock_nuevo: Decimal
    referencia_tipo: str | None
    referencia_id: str | None
    motivo: str | None
    user_id: str
    created_at: datetime


class AjusteStockResultSchema(BaseModel):
    movimiento: StockMovementReadSchema
    stock_anterior: Decimal
    stock_nuevo: Decimal
