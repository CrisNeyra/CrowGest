"""Rutas REST de maestros comerciales."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.maestros.comercial import ComercialService
from app.modules.maestros.schemas import (
    BonificacionCreateSchema,
    BonificacionReadSchema,
    BonificacionUpdateSchema,
    CondicionVentaCreateSchema,
    CondicionVentaReadSchema,
    CondicionVentaUpdateSchema,
    TipoComprobanteCreateSchema,
    TipoComprobanteReadSchema,
    TipoComprobanteUpdateSchema,
    VendedorCreateSchema,
    VendedorReadSchema,
    VendedorUpdateSchema,
)

router = APIRouter(prefix="/maestros", tags=["maestros-comerciales"])


def _service(db: Session = Depends(get_db)) -> ComercialService:
    return ComercialService(db)


@router.get("/vendedores", response_model=list[VendedorReadSchema])
def listar_vendedores(
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[VendedorReadSchema]:
    return service.list_vendedores()


@router.post(
    "/vendedores",
    response_model=VendedorReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_vendedor(
    data: VendedorCreateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> VendedorReadSchema:
    return service.create_vendedor(data)


@router.patch("/vendedores/{item_id}", response_model=VendedorReadSchema)
def actualizar_vendedor(
    item_id: str,
    data: VendedorUpdateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> VendedorReadSchema:
    return service.update_vendedor(item_id, data)


@router.delete("/vendedores/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_vendedor(
    item_id: str,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_vendedor(item_id)


@router.get("/condiciones-venta", response_model=list[CondicionVentaReadSchema])
def listar_condiciones(
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[CondicionVentaReadSchema]:
    return service.list_condiciones()


@router.post(
    "/condiciones-venta",
    response_model=CondicionVentaReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_condicion(
    data: CondicionVentaCreateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> CondicionVentaReadSchema:
    return service.create_condicion(data)


@router.patch("/condiciones-venta/{item_id}", response_model=CondicionVentaReadSchema)
def actualizar_condicion(
    item_id: str,
    data: CondicionVentaUpdateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> CondicionVentaReadSchema:
    return service.update_condicion(item_id, data)


@router.delete("/condiciones-venta/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_condicion(
    item_id: str,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_condicion(item_id)


@router.get("/tipos-comprobante", response_model=list[TipoComprobanteReadSchema])
def listar_tipos(
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[TipoComprobanteReadSchema]:
    return service.list_tipos()


@router.post(
    "/tipos-comprobante",
    response_model=TipoComprobanteReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_tipo(
    data: TipoComprobanteCreateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> TipoComprobanteReadSchema:
    return service.create_tipo(data)


@router.patch("/tipos-comprobante/{item_id}", response_model=TipoComprobanteReadSchema)
def actualizar_tipo(
    item_id: str,
    data: TipoComprobanteUpdateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> TipoComprobanteReadSchema:
    return service.update_tipo(item_id, data)


@router.delete("/tipos-comprobante/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_tipo(
    item_id: str,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_tipo(item_id)


@router.get("/bonificaciones", response_model=list[BonificacionReadSchema])
def listar_bonificaciones(
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[BonificacionReadSchema]:
    return service.list_bonificaciones()


@router.post(
    "/bonificaciones",
    response_model=BonificacionReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_bonificacion(
    data: BonificacionCreateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> BonificacionReadSchema:
    return service.create_bonificacion(data)


@router.patch("/bonificaciones/{item_id}", response_model=BonificacionReadSchema)
def actualizar_bonificacion(
    item_id: str,
    data: BonificacionUpdateSchema,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> BonificacionReadSchema:
    return service.update_bonificacion(item_id, data)


@router.delete("/bonificaciones/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_bonificacion(
    item_id: str,
    service: ComercialService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_bonificacion(item_id)
