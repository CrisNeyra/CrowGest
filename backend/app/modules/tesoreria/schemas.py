"""Esquemas del modulo tesoreria."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CuentaCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    tipo: str = Field(min_length=1, max_length=32)
    saldo: Decimal = Field(default=Decimal("0"))


class CuentaReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    tipo: str
    saldo: Decimal
    activa: bool
    created_at: datetime


class MovimientoCreateSchema(BaseModel):
    cuenta_id: str
    tipo: str
    monto: Decimal = Field(gt=0)
    concepto: str | None = None
    referencia: str | None = None


class MovimientoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cuenta_id: str
    tipo: str
    monto: Decimal
    concepto: str | None
    referencia: str | None
    conciliado: bool = False
    anulado: bool = False
    created_at: datetime


class PagoCreateSchema(BaseModel):
    cliente_id: str | None = None
    proveedor_id: str | None = None
    monto: Decimal = Field(gt=0)
    metodo: str
    concepto: str | None = None


class PagoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cliente_id: str | None
    proveedor_id: str | None
    monto: Decimal
    metodo: str
    concepto: str | None
    estado: str
    created_at: datetime
