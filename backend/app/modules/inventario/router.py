"""Rutas REST del modulo inventario."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.inventario.schemas import (
    AjusteStockResultSchema,
    AjusteStockSchema,
    StockMovementReadSchema,
)
from app.modules.inventario.service import InventarioService

router = APIRouter(prefix="/inventario", tags=["inventario"])


def _service(db: Session = Depends(get_db)) -> InventarioService:
    return InventarioService(db)


@router.get("/movimientos", response_model=list[StockMovementReadSchema])
def listar_movimientos(
    producto_id: str | None = Query(default=None),
    desde: datetime | None = Query(default=None),
    hasta: datetime | None = Query(default=None),
    service: InventarioService = Depends(_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[StockMovementReadSchema]:
    return service.list_movimientos(producto_id=producto_id, desde=desde, hasta=hasta)


@router.post(
    "/ajustes",
    response_model=AjusteStockResultSchema,
    status_code=status.HTTP_201_CREATED,
)
def ajustar_stock(
    data: AjusteStockSchema,
    service: InventarioService = Depends(_service),
    user: CurrentUser = Depends(require_permission("stock:adjust")),
) -> AjusteStockResultSchema:
    return service.ajustar_stock_manual(data, user)
