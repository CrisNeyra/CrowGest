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
    items: list[CompraLineaSchema]
    total: Decimal = Field(ge=0)


class RemitoCompraReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    orden_id: str
    proveedor_id: str
    total: Decimal
    items: list[dict[str, Any]]
    estado: str
    created_at: datetime


class ComprobanteProveedorCreateSchema(BaseModel):
    proveedor_id: str
    numero: str
    tipo: str = "FA"
    items: list[CompraLineaSchema]
    total: Decimal = Field(ge=0)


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
    created_at: datetime
