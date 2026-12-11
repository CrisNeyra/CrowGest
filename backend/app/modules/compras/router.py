"""Rutas REST del modulo compras."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.compras.extraccion import (
    ComprobanteExtractedSchema,
    ComprobanteExtractRequest,
    extract_comprobante_from_text,
)
from app.modules.compras.schemas import (
    AnularComprobanteProveedorSchema,
    AnularRemitoCompraSchema,
    ComprobanteProveedorCreateSchema,
    ComprobanteProveedorReadSchema,
    ComprobanteProveedorUpdateSchema,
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
    _user: CurrentUser = Depends(require_permission("purchases:create")),
) -> list[OrdenCompraReadSchema]:
    return service.list_ordenes()


@router.post("/ordenes", response_model=OrdenCompraReadSchema, status_code=status.HTTP_201_CREATED)
def crear_orden(
    data: OrdenCompraCreateSchema,
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("purchases:create")),
) -> OrdenCompraReadSchema:
    return service.create_orden(data)


@router.post("/ordenes/{orden_id}/autorizar", response_model=OrdenCompraReadSchema)
def autorizar_orden(
    orden_id: str,
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("purchases:authorize")),
) -> OrdenCompraReadSchema:
    return service.autorizar_orden(orden_id)


@router.post("/ordenes/{orden_id}/cancelar", response_model=OrdenCompraReadSchema)
def cancelar_orden(
    orden_id: str,
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("purchases:create")),
) -> OrdenCompraReadSchema:
    return service.cancelar_orden(orden_id)


@router.get("/remitos", response_model=list[RemitoCompraReadSchema])
def listar_remitos_compra(
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("purchases:receive")),
) -> list[RemitoCompraReadSchema]:
    return service.list_remitos_compra()


@router.post("/remitos", response_model=RemitoCompraReadSchema, status_code=status.HTTP_201_CREATED)
def crear_remito_compra(
    data: RemitoCompraCreateSchema,
    service: ComprasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("purchases:receive")),
) -> RemitoCompraReadSchema:
    return service.create_remito_compra(data, user)


@router.post("/remitos/{remito_id}/anular", response_model=RemitoCompraReadSchema)
def anular_remito_compra(
    remito_id: str,
    data: AnularRemitoCompraSchema,
    service: ComprasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("purchases:return")),
) -> RemitoCompraReadSchema:
    return service.anular_remito_compra(remito_id, user, data.motivo)


@router.get("/comprobantes", response_model=list[ComprobanteProveedorReadSchema])
def listar_comprobantes_proveedor(
    service: ComprasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("purchases:create")),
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
    user: CurrentUser = Depends(require_permission("purchases:create")),
) -> ComprobanteProveedorReadSchema:
    return service.create_comprobante_proveedor(data, user)


@router.patch("/comprobantes/{comprobante_id}", response_model=ComprobanteProveedorReadSchema)
def actualizar_comprobante_proveedor(
    comprobante_id: str,
    data: ComprobanteProveedorUpdateSchema,
    service: ComprasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("purchases:create")),
) -> ComprobanteProveedorReadSchema:
    return service.update_comprobante_proveedor(comprobante_id, data, user)


@router.post("/comprobantes/{comprobante_id}/anular", response_model=ComprobanteProveedorReadSchema)
def anular_comprobante_proveedor(
    comprobante_id: str,
    data: AnularComprobanteProveedorSchema,
    service: ComprasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("purchases:create")),
) -> ComprobanteProveedorReadSchema:
    return service.anular_comprobante_proveedor(comprobante_id, data, user)


@router.post("/comprobantes/extraer", response_model=ComprobanteExtractedSchema)
def extraer_comprobante_proveedor(
    data: ComprobanteExtractRequest,
    _user: CurrentUser = Depends(require_permission("purchases:create")),
) -> ComprobanteExtractedSchema:
    """Extrae datos de un texto/OCR; no persiste (humano confirma)."""
    return extract_comprobante_from_text(data.texto)
