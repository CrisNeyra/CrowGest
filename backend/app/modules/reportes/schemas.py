"""Schemas de reportes."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

ComisionModo = Literal[
    "facturado",
    "cobrado",
    "acreditado",
    "sin_acreditar",
    "producto",
]

ExportFormato = Literal["csv", "xlsx", "pdf"]


class ResumenVentasSchema(BaseModel):
    total_comprobantes: int
    total_facturado: Decimal
    pedidos_pendientes: int
    pedidos_autorizados: int


class ResumenMaestrosSchema(BaseModel):
    clientes: int
    productos: int
    proveedores: int


class ComisionVendedorSchema(BaseModel):
    vendedor_id: str
    vendedor: str
    comision_porcentaje: Decimal
    operaciones: int
    base_facturada: Decimal
    base_cobrada: Decimal
    base_acreditada: Decimal
    base_sin_acreditar: Decimal
    base_productos: Decimal
    base_calculo: Decimal
    comision: Decimal


class ComisionDetalleSchema(BaseModel):
    id: str
    fecha: datetime | None = None
    comprobante: str
    tipo: str
    base: Decimal
    comision: Decimal


class TablaReporteSchema(BaseModel):
    tipo: str
    columns: list[str]
    rows: list[dict[str, Any]] = Field(default_factory=list)
