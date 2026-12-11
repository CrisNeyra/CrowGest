"""Esquemas del modulo compras."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CompraLineaSchema(BaseModel):
    producto_id: str
    cantidad: Decimal = Field(gt=0)
    precio_unitario: Decimal = Field(ge=0)
    subtotal: Decimal = Field(ge=0)
    nombre: str | None = None


class OrdenCompraCreateSchema(BaseModel):
    proveedor_id: str
    proveedor_nombre: str | None = None
    items: list[CompraLineaSchema]
    observaciones: str | None = None


class OrdenCompraReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    proveedor_id: str
    proveedor_nombre: str | None
    estado: str
    neto: Decimal | None = None
    iva: Decimal | None = None
    total: Decimal
    items: list[dict[str, Any]]
    observaciones: str | None
    created_at: datetime


class RemitoCompraCreateSchema(BaseModel):
    orden_id: str
    proveedor_id: str
    items: list[CompraLineaSchema] = Field(default_factory=list)
    total: Decimal = Field(ge=0)
    observaciones: str | None = None
    numero_proveedor: str | None = Field(default=None, max_length=32)
    fecha_proveedor: str | None = Field(default=None, max_length=10)


class AnularRemitoCompraSchema(BaseModel):
    motivo: str | None = Field(default=None, max_length=500)


class RemitoCompraReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    orden_id: str
    proveedor_id: str
    total: Decimal
    items: list[dict[str, Any]]
    numero_proveedor: str | None = None
    fecha_proveedor: str | None = None
    observaciones: str | None = None
    estado: str
    created_at: datetime


class ComprobanteProveedorCreateSchema(BaseModel):
    proveedor_id: str
    numero: str = Field(min_length=1, max_length=32)
    tipo: str = "FA"
    items: list[CompraLineaSchema] = Field(default_factory=list)
    total: Decimal = Field(ge=0)
    remito_ids: list[str] = Field(default_factory=list)
    observaciones: str | None = Field(default=None, max_length=2000)
    fecha_emision: str | None = Field(default=None, max_length=10)
    fecha_vencimiento: str | None = Field(default=None, max_length=10)


class ComprobanteProveedorUpdateSchema(BaseModel):
    numero: str | None = Field(default=None, min_length=1, max_length=32)
    observaciones: str | None = Field(default=None, max_length=2000)
    fecha_emision: str | None = Field(default=None, max_length=10)
    fecha_vencimiento: str | None = Field(default=None, max_length=10)


class AnularComprobanteProveedorSchema(BaseModel):
    motivo: str = Field(min_length=3, max_length=500)


class ComprobanteProveedorReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    proveedor_id: str
    tipo: str
    total: Decimal
    saldo_pendiente: Decimal
    items: list[dict[str, Any]]
    estado: str
    observaciones: str | None = None
    fecha_emision: str | None = None
    fecha_vencimiento: str | None = None
    remito_ids: list[str] = Field(default_factory=list)
    orden_ids: list[str] = Field(default_factory=list)
    created_at: datetime
