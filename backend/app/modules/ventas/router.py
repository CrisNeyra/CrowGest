"""Rutas REST del modulo ventas / comprobantes fiscales."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.ventas.operaciones_schemas import (
    AnularRemitoSchema,
    PedidoCreateSchema,
    PedidoReadSchema,
    PresupuestoCreateSchema,
    PresupuestoReadSchema,
    RemitoCreateSchema,
    RemitoReadSchema,
    VentaMostradorReadSchema,
)
from app.modules.ventas.operaciones_service import VentasOperacionesService
from app.modules.ventas.schemas import (
    ComprobanteCreateSchema,
    ComprobanteReadSchema,
    DesvincularResultSchema,
    DesvincularSchema,
    EmitirComprobanteSchema,
    NotaCreditoSchema,
)
from app.modules.ventas.service import VentasService

router = APIRouter(prefix="/ventas", tags=["ventas"])


def _service(db: Session = Depends(get_db)) -> VentasService:
    return VentasService(db)


def _operaciones(db: Session = Depends(get_db)) -> VentasOperacionesService:
    return VentasOperacionesService(db)


@router.get("/presupuestos", response_model=list[PresupuestoReadSchema])
def listar_presupuestos(
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> list[PresupuestoReadSchema]:
    return service.list_presupuestos()


@router.post(
    "/presupuestos",
    response_model=PresupuestoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_presupuesto(
    data: PresupuestoCreateSchema,
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> PresupuestoReadSchema:
    return service.create_presupuesto(data)

@router.post("/presupuestos/{presupuesto_id}/anular", response_model=PresupuestoReadSchema)
def anular_presupuesto(
    presupuesto_id: str,
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> PresupuestoReadSchema:
    return service.anular_presupuesto(presupuesto_id)


@router.post(
    "/presupuestos/{presupuesto_id}/convertir-pedido",
    response_model=PedidoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def convertir_presupuesto_a_pedido(
    presupuesto_id: str,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:create")),
) -> PedidoReadSchema:
    return service.convertir_presupuesto_a_pedido(presupuesto_id, user)


@router.get("/pedidos", response_model=list[PedidoReadSchema])
def listar_pedidos(
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> list[PedidoReadSchema]:
    return service.list_pedidos()


@router.post(
    "/pedidos",
    response_model=PedidoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_pedido(
    data: PedidoCreateSchema,
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> PedidoReadSchema:
    return service.create_pedido(data)


@router.post("/pedidos/{pedido_id}/autorizar", response_model=PedidoReadSchema)
def autorizar_pedido(
    pedido_id: str,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:authorize")),
) -> PedidoReadSchema:
    return service.autorizar_pedido(pedido_id, user)


@router.post("/pedidos/{pedido_id}/cancelar", response_model=PedidoReadSchema)
def cancelar_pedido(
    pedido_id: str,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:authorize")),
) -> PedidoReadSchema:
    return service.cancelar_pedido(pedido_id, user)


@router.get("/remitos", response_model=list[RemitoReadSchema])
def listar_remitos(
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:dispatch")),
) -> list[RemitoReadSchema]:
    return service.list_remitos()


@router.post(
    "/remitos",
    response_model=RemitoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_remito(
    data: RemitoCreateSchema,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:dispatch")),
) -> RemitoReadSchema:
    return service.create_remito(data, user)


@router.post("/remitos/{remito_id}/anular", response_model=RemitoReadSchema)
def anular_remito(
    remito_id: uuid.UUID,
    data: AnularRemitoSchema,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:dispatch")),
) -> RemitoReadSchema:
    return service.anular_remito(str(remito_id), user, data.motivo)


@router.get("/mostrador", response_model=list[VentaMostradorReadSchema])
def listar_mostrador(
    service: VentasOperacionesService = Depends(_operaciones),
    _user: CurrentUser = Depends(require_permission("orders:create")),
) -> list[VentaMostradorReadSchema]:
    return service.list_ventas_mostrador()


@router.post(
    "/mostrador",
    response_model=VentaMostradorReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_mostrador(
    data: PedidoCreateSchema,
    service: VentasOperacionesService = Depends(_operaciones),
    user: CurrentUser = Depends(require_permission("orders:dispatch")),
) -> VentaMostradorReadSchema:
    return service.create_venta_mostrador(data, user)


@router.get("/comprobantes", response_model=list[ComprobanteReadSchema])
def listar_comprobantes(
    service: VentasService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("invoices:create")),
) -> list[ComprobanteReadSchema]:
    return service.listar_comprobantes()


@router.post(
    "/comprobantes",
    response_model=ComprobanteReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_comprobante(
    data: ComprobanteCreateSchema,
    service: VentasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("invoices:create")),
) -> ComprobanteReadSchema:
    return service.crear_comprobante_borrador(data, user)


@router.post("/comprobantes/{comprobante_id}/emitir", response_model=ComprobanteReadSchema)
def emitir_comprobante(
    comprobante_id: uuid.UUID,
    data: EmitirComprobanteSchema,
    service: VentasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("invoices:fiscal")),
) -> ComprobanteReadSchema:
    return service.emitir_comprobante_fiscal(comprobante_id, data, user)

@router.post(
    "/comprobantes/{comprobante_id}/nota-credito",
    response_model=ComprobanteReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def nota_credito(
    comprobante_id: uuid.UUID,
    data: NotaCreditoSchema,
    service: VentasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("invoices:fiscal")),
) -> ComprobanteReadSchema:
    return service.crear_nota_credito(comprobante_id, data, user)


@router.post(
    "/remitos/{remito_id}/vincular/{comprobante_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def vincular_remito(
    remito_id: uuid.UUID,
    comprobante_id: uuid.UUID,
    service: VentasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("invoices:create")),
) -> None:
    service.vincular_remito_comprobante(remito_id, comprobante_id, user)


@router.post(
    "/remitos/{remito_id}/desvincular/{comprobante_id}",
    response_model=DesvincularResultSchema,
)
def desvincular_remito(
    remito_id: uuid.UUID,
    comprobante_id: uuid.UUID,
    data: DesvincularSchema,
    service: VentasService = Depends(_service),
    user: CurrentUser = Depends(require_permission("invoices:fiscal")),
) -> DesvincularResultSchema:
    return service.desvincular_remito_comprobante(remito_id, comprobante_id, data, user)
