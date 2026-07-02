"""Modulo reportes y comisiones (lectura agregada)."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_db
from app.modules.maestros.models import Customer, Product, Supplier
from app.modules.ventas.models import Comprobante
from app.modules.ventas.operaciones_models import Pedido

router = APIRouter(prefix="/reportes", tags=["reportes"])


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
    total_pedidos: int
    total_monto: Decimal


@router.get("/ventas/resumen", response_model=ResumenVentasSchema)
def resumen_ventas(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> ResumenVentasSchema:
    total_comp = db.scalar(select(func.count()).select_from(Comprobante)) or 0
    total_fact = db.scalar(select(func.coalesce(func.sum(Comprobante.total), 0))) or Decimal("0")
    pendientes = (
        db.scalar(select(func.count()).select_from(Pedido).where(Pedido.estado == "pending")) or 0
    )
    autorizados = (
        db.scalar(
            select(func.count()).select_from(Pedido).where(Pedido.estado == "authorized")
        )
        or 0
    )
    return ResumenVentasSchema(
        total_comprobantes=int(total_comp),
        total_facturado=Decimal(str(total_fact)),
        pedidos_pendientes=int(pendientes),
        pedidos_autorizados=int(autorizados),
    )


@router.get("/maestros/resumen", response_model=ResumenMaestrosSchema)
def resumen_maestros(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> ResumenMaestrosSchema:
    return ResumenMaestrosSchema(
        clientes=int(db.scalar(select(func.count()).select_from(Customer)) or 0),
        productos=int(db.scalar(select(func.count()).select_from(Product)) or 0),
        proveedores=int(db.scalar(select(func.count()).select_from(Supplier)) or 0),
    )


@router.get("/comisiones", response_model=list[ComisionVendedorSchema])
def listar_comisiones(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> list[ComisionVendedorSchema]:
    """Placeholder: comisiones por vendedor cuando exista vendedor_id en pedidos."""
    _ = db
    return []
