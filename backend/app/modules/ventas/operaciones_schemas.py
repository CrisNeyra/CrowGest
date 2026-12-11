"""Esquemas de presupuestos y pedidos."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentoLineaSchema(BaseModel):
    producto_id: str
    cantidad: Decimal = Field(gt=0)
    precio_unitario: Decimal = Field(ge=0)
    subtotal: Decimal = Field(ge=0)
    nombre: str | None = None


class PresupuestoCreateSchema(BaseModel):
    cliente_id: str
    cliente_nombre: str | None = None
    items: list[DocumentoLineaSchema]
    observaciones: str | None = None
    metadata: dict[str, Any] | None = None


class PresupuestoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    cliente_id: str
    cliente_nombre: str | None
    estado: str
    total: Decimal
    items: list[dict[str, Any]]
    observaciones: str | None
    metadata: dict[str, Any] | None = Field(default=None, validation_alias="metadata_")
    pedido_id: str | None
    created_at: datetime


class PedidoCreateSchema(BaseModel):
    cliente_id: str
    cliente_nombre: str | None = None
    presupuesto_id: str | None = None
    presupuesto_numero: str | None = None
    items: list[DocumentoLineaSchema]
    observaciones: str | None = None
    metadata: dict[str, Any] | None = None


class PedidoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    cliente_id: str
    cliente_nombre: str | None
    presupuesto_id: str | None
    presupuesto_numero: str | None
    remito_id: str | None
    estado: str
    total: Decimal
    items: list[dict[str, Any]]
    observaciones: str | None
    metadata: dict[str, Any] | None = Field(default=None, validation_alias="metadata_")
    fecha_autorizacion: datetime | None
    created_at: datetime


class RemitoCreateSchema(BaseModel):
    pedido_id: str | None = None
    pedido_ids: list[str] = Field(default_factory=list)
    pedido_numero: str | None = None
    cliente_id: str
    items: list[DocumentoLineaSchema]
    observaciones: str | None = None
    total: Decimal = Field(ge=0)
    fecha: datetime | None = None


class AnularRemitoSchema(BaseModel):
    motivo: str | None = Field(default=None, max_length=500)


class RemitoReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    pedido_id: str
    pedido_numero: str
    pedido_ids: list[str] | None = None
    cliente_id: str
    total: Decimal
    items: list[dict[str, Any]]
    observaciones: str | None
    estado: str
    stock_revertido: bool
    factura_ids: list[str] = Field(default_factory=list)
    fecha_emision: datetime | None = None
    created_at: datetime


class VentaMostradorReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numero: str
    cliente_id: str
    total: Decimal
    items: list[dict[str, Any]]
    pedido_id: str | None
    remito_id: str | None
    estado: str
    created_at: datetime
