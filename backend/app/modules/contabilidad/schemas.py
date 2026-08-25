"""Esquemas Pydantic del modulo contabilidad."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CuentaReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo: str
    nombre: str
    tipo: str
    imputable: bool
    activa: bool


class LineaCreateSchema(BaseModel):
    cuenta_codigo: str | None = None
    cuenta_id: str | None = None
    detalle: str | None = None
    debe: Decimal = Field(default=Decimal("0"), ge=0)
    haber: Decimal = Field(default=Decimal("0"), ge=0)


class AsientoCreateSchema(BaseModel):
    concepto: str = Field(min_length=1, max_length=255)
    lineas: list[LineaCreateSchema]
    origen_tipo: str | None = "manual"
    origen_id: str | None = None


class LineaReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cuenta_id: str
    detalle: str | None
    debe: Decimal
    haber: Decimal
    orden: int
    cuenta_codigo: str | None = None
    cuenta_nombre: str | None = None


class AsientoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    fecha: datetime
    concepto: str
    origen_tipo: str | None
    origen_id: str | None
    es_estorno: bool
    asiento_origen_id: str | None
    periodo_id: str
    lineas: list[LineaReadSchema]


class PeriodoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    anio: int
    estado: str


class MayorRowSchema(BaseModel):
    fecha: datetime
    asiento_numero: str
    concepto: str
    debe: Decimal
    haber: Decimal
    saldo: Decimal


class BalanceRowSchema(BaseModel):
    cuenta_id: str
    codigo: str
    nombre: str
    tipo: str
    debe: Decimal
    haber: Decimal
    saldo: Decimal


class IvaRowSchema(BaseModel):
    fecha: datetime
    tipo: str
    numero: str
    contraparte: str
    neto: Decimal
    iva: Decimal
    total: Decimal
    alicuota: Decimal
