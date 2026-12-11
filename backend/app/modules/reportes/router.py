"""Modulo reportes y comisiones (lectura agregada)."""

from __future__ import annotations

from datetime import date
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.reportes.schemas import (
    ComisionDetalleSchema,
    ComisionModo,
    ComisionVendedorSchema,
    ExportFormato,
    ResumenMaestrosSchema,
    ResumenVentasSchema,
    TablaReporteSchema,
)
from app.modules.reportes.service import ReportesService

router = APIRouter(prefix="/reportes", tags=["reportes"])


def _service(db: Session = Depends(get_db)) -> ReportesService:
    return ReportesService(db)


@router.get("/ventas/resumen", response_model=ResumenVentasSchema)
def resumen_ventas(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> ResumenVentasSchema:
    return service.resumen_ventas(fecha_desde, fecha_hasta)


@router.get("/maestros/resumen", response_model=ResumenMaestrosSchema)
def resumen_maestros(
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> ResumenMaestrosSchema:
    return service.resumen_maestros()


@router.get("/comisiones", response_model=list[ComisionVendedorSchema])
def listar_comisiones(
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    vendedor_id: str | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    limit: int = Query(default=100, ge=1, le=200),
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> list[ComisionVendedorSchema]:
    return service.listar_comisiones(
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        vendedor_id=vendedor_id,
        modo=modo,
        limit=limit,
    )


@router.get("/comisiones/detalle", response_model=list[ComisionDetalleSchema])
def detalle_comisiones(
    vendedor_id: str = Query(min_length=1),
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> list[ComisionDetalleSchema]:
    return service.detalle_comisiones(
        vendedor_id=vendedor_id,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        modo=modo,
    )


@router.get("/tablas/{tipo}", response_model=TablaReporteSchema)
def tabla_reporte(
    tipo: str,
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    cliente_id: str | None = Query(default=None),
    producto_id: str | None = Query(default=None),
    vendedor_id: str | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    busqueda: str = Query(default=""),
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> TablaReporteSchema:
    return service.tabla_reporte(
        tipo,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        cliente_id=cliente_id,
        producto_id=producto_id,
        vendedor_id=vendedor_id,
        modo=modo,
        busqueda=busqueda,
    )


@router.get("/export")
def exportar_reporte(
    tipo: str = Query(min_length=1),
    formato: ExportFormato = Query(default="xlsx"),
    fecha_desde: date | None = Query(default=None),
    fecha_hasta: date | None = Query(default=None),
    cliente_id: str | None = Query(default=None),
    producto_id: str | None = Query(default=None),
    vendedor_id: str | None = Query(default=None),
    modo: ComisionModo = Query(default="facturado"),
    busqueda: str = Query(default=""),
    service: ReportesService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> Response:
    payload, media, filename = service.exportar(
        tipo,
        formato,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        cliente_id=cliente_id,
        producto_id=producto_id,
        vendedor_id=vendedor_id,
        modo=modo,
        busqueda=busqueda,
    )
    quoted = quote(filename)
    return Response(
        content=payload,
        media_type=media,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"},
    )
