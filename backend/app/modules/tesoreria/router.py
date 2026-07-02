"""Rutas REST del modulo tesoreria."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_db
from app.modules.tesoreria.schemas import (
    CuentaCreateSchema,
    CuentaReadSchema,
    MovimientoCreateSchema,
    MovimientoReadSchema,
    PagoCreateSchema,
    PagoReadSchema,
)
from app.modules.tesoreria.service import TesoreriaService

router = APIRouter(prefix="/tesoreria", tags=["tesoreria"])


def _service(db: Session = Depends(get_db)) -> TesoreriaService:
    return TesoreriaService(db)


@router.get("/cuentas", response_model=list[CuentaReadSchema])
def listar_cuentas(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[CuentaReadSchema]:
    return service.list_cuentas()


@router.post("/cuentas", response_model=CuentaReadSchema, status_code=status.HTTP_201_CREATED)
def crear_cuenta(
    data: CuentaCreateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> CuentaReadSchema:
    return service.create_cuenta(data)


@router.get("/movimientos", response_model=list[MovimientoReadSchema])
def listar_movimientos(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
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
    _user: CurrentUser = Depends(get_current_user),
) -> MovimientoReadSchema:
    return service.create_movimiento(data)


@router.get("/pagos", response_model=list[PagoReadSchema])
def listar_pagos(
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[PagoReadSchema]:
    return service.list_pagos()


@router.post("/pagos", response_model=PagoReadSchema, status_code=status.HTTP_201_CREATED)
def crear_pago(
    data: PagoCreateSchema,
    service: TesoreriaService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> PagoReadSchema:
    return service.create_pago(data)
