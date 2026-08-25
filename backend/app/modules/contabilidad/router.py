"""Rutas REST de contabilidad."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.contabilidad.schemas import (
    AsientoCreateSchema,
    AsientoReadSchema,
    BalanceRowSchema,
    CuentaReadSchema,
    IvaRowSchema,
    MayorRowSchema,
    PeriodoReadSchema,
)
from app.modules.contabilidad.service import ContabilidadService

router = APIRouter(prefix="/contabilidad", tags=["contabilidad"])


def _service(db: Session = Depends(get_db)) -> ContabilidadService:
    return ContabilidadService(db)


@router.get("/plan", response_model=list[CuentaReadSchema])
def listar_plan(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[CuentaReadSchema]:
    return service.list_cuentas()


@router.get("/periodos", response_model=list[PeriodoReadSchema])
def listar_periodos(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[PeriodoReadSchema]:
    return service.list_periodos()


@router.post("/periodos/{periodo_id}/cerrar", response_model=PeriodoReadSchema)
def cerrar_periodo(
    periodo_id: str,
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:close")),
) -> PeriodoReadSchema:
    return service.cerrar_periodo(periodo_id)


@router.get("/asientos", response_model=list[AsientoReadSchema])
def listar_asientos(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[AsientoReadSchema]:
    return service.list_asientos()


@router.post(
    "/asientos",
    response_model=AsientoReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_asiento(
    data: AsientoCreateSchema,
    service: ContabilidadService = Depends(_service),
    user: CurrentUser = Depends(require_permission("accounting:write")),
) -> AsientoReadSchema:
    return service.registrar_asiento(data, user.uid)


@router.get("/diario", response_model=list[AsientoReadSchema])
def libro_diario(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[AsientoReadSchema]:
    return service.list_asientos()


@router.get("/mayor", response_model=list[MayorRowSchema])
def libro_mayor(
    cuenta: str = Query(..., min_length=1, description="Codigo de cuenta"),
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[MayorRowSchema]:
    return service.mayor(cuenta)


@router.get("/balance", response_model=list[BalanceRowSchema])
def balance_sumas_saldos(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[BalanceRowSchema]:
    return service.balance()


@router.get("/iva/ventas", response_model=list[IvaRowSchema])
def libro_iva_ventas(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[IvaRowSchema]:
    return service.libro_iva_ventas()


@router.get("/iva/compras", response_model=list[IvaRowSchema])
def libro_iva_compras(
    service: ContabilidadService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("accounting:read")),
) -> list[IvaRowSchema]:
    return service.libro_iva_compras()
