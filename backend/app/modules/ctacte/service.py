"""Servicio de cuenta corriente: saldos atomicos de clientes y proveedores."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.modules.ctacte.models import CtaCteMovimiento
from app.modules.maestros.models import Customer, Supplier


def _lock_if_postgres(db: Session, stmt: Select[Any]) -> Select[Any]:
    if db.get_bind().dialect.name == "postgresql":
        return stmt.with_for_update()
    return stmt


def apply_customer_saldo(
    db: Session,
    customer_id: str | None,
    delta: Decimal,
    *,
    concepto: str = "ajuste_saldo",
) -> None:
    if not customer_id:
        return
    stmt = _lock_if_postgres(db, select(Customer).where(Customer.id == customer_id))
    customer = db.scalar(stmt)
    if customer is None:
        return
    customer.saldo = Decimal(str(customer.saldo or 0)) + Decimal(str(delta))
    db.add(
        CtaCteMovimiento(
            id=str(uuid.uuid4()),
            parte="cliente",
            parte_id=customer_id,
            delta=Decimal(str(delta)),
            saldo_resultante=customer.saldo,
            concepto=concepto,
        )
    )


def apply_supplier_saldo(
    db: Session,
    supplier_id: str | None,
    delta: Decimal,
    *,
    concepto: str = "ajuste_saldo",
) -> None:
    if not supplier_id:
        return
    stmt = _lock_if_postgres(db, select(Supplier).where(Supplier.id == supplier_id))
    supplier = db.scalar(stmt)
    if supplier is None:
        return
    supplier.saldo = Decimal(str(supplier.saldo or 0)) + Decimal(str(delta))
    db.add(
        CtaCteMovimiento(
            id=str(uuid.uuid4()),
            parte="proveedor",
            parte_id=supplier_id,
            delta=Decimal(str(delta)),
            saldo_resultante=supplier.saldo,
            concepto=concepto,
        )
    )
