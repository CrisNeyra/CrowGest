"""Modulo ctacte: saldos de clientes y proveedores."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.ctacte.models import CtaCteMovimiento
from app.modules.maestros.models import Customer, Supplier

router = APIRouter(prefix="/ctacte", tags=["ctacte"])


class SaldoClienteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    saldo: Decimal


class SaldoProveedorSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    saldo: Decimal


@router.get("/clientes", response_model=list[SaldoClienteSchema])
def saldos_clientes(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[SaldoClienteSchema]:
    rows = db.scalars(select(Customer).order_by(Customer.nombre)).all()
    return [SaldoClienteSchema.model_validate(r) for r in rows]


@router.get("/proveedores", response_model=list[SaldoProveedorSchema])
def saldos_proveedores(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[SaldoProveedorSchema]:
    rows = db.scalars(select(Supplier).order_by(Supplier.nombre)).all()
    return [SaldoProveedorSchema.model_validate(r) for r in rows]


class MovimientoCtaCteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    parte: str
    parte_id: str
    delta: Decimal
    saldo_resultante: Decimal
    concepto: str | None
    created_at: datetime


@router.get("/movimientos", response_model=list[MovimientoCtaCteSchema])
def listar_movimientos(
    parte: str | None = Query(default=None),
    parte_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reports:read")),
) -> list[MovimientoCtaCteSchema]:
    stmt = select(CtaCteMovimiento).order_by(CtaCteMovimiento.created_at.desc())
    if parte:
        stmt = stmt.where(CtaCteMovimiento.parte == parte)
    if parte_id:
        stmt = stmt.where(CtaCteMovimiento.parte_id == parte_id)
    rows = db.scalars(stmt.limit(500)).all()
    return [MovimientoCtaCteSchema.model_validate(r) for r in rows]
