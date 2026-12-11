"""Rutas REST del modulo tesoreria."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.tesoreria.conciliacion_ai import (
    ConciliacionRequestSchema,
    ConciliacionResponseSchema,
    suggest_matches,
)
from app.modules.tesoreria.schemas import (
    CuentaCreateSchema,
    CuentaReadSchema,
    CuentaUpdateSchema,
    ImportacionCreateSchema,
    ImportacionReadSchema,
    MovimientoCreateSchema,
    MovimientoReadSchema,
    PagoCreateSchema,
    PagoReadSchema,
)
from app.modules.tesoreria.service import TesoreriaService

router = APIRouter(prefix="/tesoreria", tags=["tesoreria"])


class ConciliarSchema(BaseModel):
    conciliado: bool = True


def _service(db: Session = Depends(get_db)) -> TesoreriaService:
    return TesoreriaService(db)


@router.get("/cuentas", response_model=list[CuentaReadSchema])
def listar_cuentas(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> list[CuentaReadSchema]:
    return service.list_cuentas()


@router.post("/cuentas", response_model=CuentaReadSchema, status_code=status.HTTP_201_CREATED)
def crear_cuenta(
    data: CuentaCreateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> CuentaReadSchema:
    return service.create_cuenta(data)


@router.patch("/cuentas/{cuenta_id}", response_model=CuentaReadSchema)
def actualizar_cuenta(
    cuenta_id: str,
    data: CuentaUpdateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> CuentaReadSchema:
    return service.update_cuenta(cuenta_id, data)


@router.get("/movimientos", response_model=list[MovimientoReadSchema])
def listar_movimientos(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> list[MovimientoReadSchema]:
    return service.list_movimientos()


@router.post(
    "/movimientos",
    response_model=MovimientoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_movimiento(
    data: MovimientoCreateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> MovimientoReadSchema:
    return service.create_movimiento(data)


@router.post("/movimientos/{movimiento_id}/conciliar", response_model=MovimientoReadSchema)
def conciliar_movimiento(
    movimiento_id: str,
    data: ConciliarSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> MovimientoReadSchema:
    return service.conciliar_movimiento(movimiento_id, data.conciliado)


@router.get("/pagos", response_model=list[PagoReadSchema])
def listar_pagos(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> list[PagoReadSchema]:
    return service.list_pagos()


@router.post("/pagos", response_model=PagoReadSchema, status_code=status.HTTP_201_CREATED)
def crear_pago(
    data: PagoCreateSchema,
    service: TesoreriaService = Depends(_service),
    user: CurrentUser = Depends(require_permission("payments:create")),
) -> PagoReadSchema:
    return service.create_pago(data, user)


@router.post("/pagos/{pago_id}/anular", response_model=PagoReadSchema)
def anular_pago(
    pago_id: str,
    service: TesoreriaService = Depends(_service),
    user: CurrentUser = Depends(require_permission("payments:create")),
) -> PagoReadSchema:
    return service.anular_pago(pago_id, user)


@router.post("/conciliacion/sugerencias", response_model=ConciliacionResponseSchema)
def sugerir_conciliacion(
    data: ConciliacionRequestSchema,
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> ConciliacionResponseSchema:
    """Copiloto de conciliacion: sugiere matches; no persiste (humano confirma)."""
    return suggest_matches(data)


@router.get("/importaciones", response_model=list[ImportacionReadSchema])
def listar_importaciones(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> list[ImportacionReadSchema]:
    return service.list_importaciones()


@router.post(
    "/importaciones",
    response_model=ImportacionReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_importacion(
    data: ImportacionCreateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("payments:create")),
) -> ImportacionReadSchema:
    return service.create_importacion(data)

