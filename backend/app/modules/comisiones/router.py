"""Rutas de comisiones paginadas."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.comisiones.schemas import ComisionDetallePaginaSchema, ComisionPaginaSchema
from app.modules.comisiones.service import ComisionesService
from app.modules.reportes.schemas import ComisionModo

router = APIRouter(prefix="/comisiones", tags=["comisiones"])


def _service(db: Session = Depends(get_db)) -> ComisionesService:
    return ComisionesService(db)


@router.get("", response_model=ComisionPaginaSchema)
def listar_comisiones(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    vendedor_id: str | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: ComisionesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> ComisionPaginaSchema:
    return service.pagina(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        vendedor_id=vendedor_id,
        modo=modo,
        page=page,
        page_size=page_size,
    )


@router.get("/detalle", response_model=ComisionDetallePaginaSchema)
def detalle_comisiones(
    vendedor_id: str = Query(min_length=1),
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: ComisionesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> ComisionDetallePaginaSchema:
    return service.detalle(
        vendedor_id=vendedor_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        modo=modo,
        page=page,
        page_size=page_size,
    )
