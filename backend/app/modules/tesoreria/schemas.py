"""Esquemas del modulo tesoreria."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CuentaCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    tipo: str = Field(min_length=1, max_length=32)
    saldo: Decimal = Field(default=Decimal("0"))


class CuentaUpdateSchema(BaseModel):
    activa: bool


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
    comprobante_id: str | None = None
    comprobante_proveedor_id: str | None = None
    monto: Decimal = Field(gt=0)
    metodo: str
    concepto: str | None = None


class PagoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cliente_id: str | None
    proveedor_id: str | None
    comprobante_id: str | None = None
    comprobante_proveedor_id: str | None = None
    monto: Decimal
    metodo: str
    concepto: str | None
    estado: str
    created_at: datetime


class ImportacionCreateSchema(BaseModel):
    cuenta_id: str
    file_name: str | None = None
    rows: list[dict[str, Any]] = Field(default_factory=list, max_length=500)


class ImportacionReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cuenta_id: str
    cuenta_nombre: str | None
    file_name: str | None
    total_filas: int
    conciliadas: int
    rows: list[dict[str, Any]] | None
    created_at: datetime

