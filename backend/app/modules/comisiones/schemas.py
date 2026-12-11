"""Esquemas del listado paginado de comisiones."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.reportes.schemas import ComisionDetalleSchema, ComisionVendedorSchema


class ComisionTotalesSchema(BaseModel):
    operaciones: int
    base_facturada: Decimal
    base_cobrada: Decimal
    base_acreditada: Decimal
    base_sin_acreditar: Decimal
    base_productos: Decimal
    base_calculo: Decimal
    comision: Decimal


class ComisionPaginaSchema(BaseModel):
    items: list[ComisionVendedorSchema]
    page: int
    page_size: int
    total: int
    totales: ComisionTotalesSchema


class ComisionDetallePaginaSchema(BaseModel):
    items: list[ComisionDetalleSchema]
    page: int
    page_size: int
    total: int
    comision: Decimal = Field(
        description="Suma de la comisión de todo el detalle, no solo de la página"
    )
