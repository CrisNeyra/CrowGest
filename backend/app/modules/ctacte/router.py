"""Modulo ctacte: saldos de clientes y proveedores."""

from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser, get_current_user
from app.core.db import get_db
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
    _user: CurrentUser = Depends(get_current_user),
) -> list[SaldoClienteSchema]:
    rows = db.scalars(select(Customer).order_by(Customer.nombre)).all()
    return [SaldoClienteSchema.model_validate(r) for r in rows]


@router.get("/proveedores", response_model=list[SaldoProveedorSchema])
def saldos_proveedores(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> list[SaldoProveedorSchema]:
    rows = db.scalars(select(Supplier).order_by(Supplier.nombre)).all()
    return [SaldoProveedorSchema.model_validate(r) for r in rows]
