"""Rutas REST del modulo compras."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_db
from app.modules.compras.schemas import (
    ComprobanteProveedorCreateSchema,
    ComprobanteProveedorReadSchema,
    OrdenCompraCreateSchema,
    OrdenCompraReadSchema,
    RemitoCompraCreateSchema,
    RemitoCompraReadSchema,
)
from app.modules.compras.service import ComprasService

router = APIRouter(prefix="/compras", tags=["compras"])


def _service(db: Session = Depends(get_db)) -> ComprasService:
    return ComprasService(db)


@router.get("/ordenes", response_model=list[OrdenCompraReadSchema])
def listar_ordenes(
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[OrdenCompraReadSchema]:
    return service.list_ordenes()


@router.post("/ordenes", response_model=OrdenCompraReadSchema, status_code=status.HTTP_201_CREATED)
def crear_orden(
    data: OrdenCompraCreateSchema,
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> OrdenCompraReadSchema:
    return service.create_orden(data)


@router.get("/remitos", response_model=list[RemitoCompraReadSchema])
def listar_remitos_compra(
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[RemitoCompraReadSchema]:
    return service.list_remitos_compra()


@router.post("/remitos", response_model=RemitoCompraReadSchema, status_code=status.HTTP_201_CREATED)
def crear_remito_compra(
    data: RemitoCompraCreateSchema,
    service: ComprasService = Depends(_service),
    user: CurrentUser = Depends(get_current_user),
) -> RemitoCompraReadSchema:
    return service.create_remito_compra(data, user)


@router.get("/comprobantes", response_model=list[ComprobanteProveedorReadSchema])
def listar_comprobantes_proveedor(
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[ComprobanteProveedorReadSchema]:
    return service.list_comprobantes_proveedor()


@router.post(
    "/comprobantes",
    response_model=ComprobanteProveedorReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_comprobante_proveedor(
    data: ComprobanteProveedorCreateSchema,
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> ComprobanteProveedorReadSchema:
    return service.create_comprobante_proveedor(data)
