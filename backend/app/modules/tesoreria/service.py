"""Servicio del modulo tesoreria."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.tesoreria.models import CuentaTesoreria, MovimientoTesoreria, Pago
from app.modules.tesoreria.schemas import (
    CuentaCreateSchema,
    CuentaReadSchema,
    MovimientoCreateSchema,
    MovimientoReadSchema,
    PagoCreateSchema,
    PagoReadSchema,
)


class TesoreriaService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_cuentas(self) -> list[CuentaReadSchema]:
        rows = self._db.scalars(
            select(CuentaTesoreria).order_by(CuentaTesoreria.nombre)
        ).all()
        return [CuentaReadSchema.model_validate(r) for r in rows]

    def create_cuenta(self, data: CuentaCreateSchema) -> CuentaReadSchema:
        cuenta = CuentaTesoreria(
            id=str(uuid.uuid4()),
            nombre=data.nombre,
            tipo=data.tipo,
            saldo=data.saldo,
            activa=True,
        )
        self._db.add(cuenta)
        self._db.commit()
        self._db.refresh(cuenta)
        return CuentaReadSchema.model_validate(cuenta)

    def list_movimientos(self) -> list[MovimientoReadSchema]:
        rows = self._db.scalars(
            select(MovimientoTesoreria).order_by(MovimientoTesoreria.created_at.desc())
        ).all()
        return [MovimientoReadSchema.model_validate(r) for r in rows]

    def create_movimiento(self, data: MovimientoCreateSchema) -> MovimientoReadSchema:
        cuenta = self._db.get(CuentaTesoreria, data.cuenta_id)
        if cuenta is not None:
            delta = data.monto if data.tipo == "ingreso" else -data.monto
            cuenta.saldo = Decimal(str(cuenta.saldo)) + delta

        mov = MovimientoTesoreria(
            id=str(uuid.uuid4()),
            cuenta_id=data.cuenta_id,
            tipo=data.tipo,
            monto=data.monto,
            concepto=data.concepto,
            referencia=data.referencia,
        )
        self._db.add(mov)
        self._db.commit()
        self._db.refresh(mov)
        return MovimientoReadSchema.model_validate(mov)

    def list_pagos(self) -> list[PagoReadSchema]:
        rows = self._db.scalars(select(Pago).order_by(Pago.created_at.desc())).all()
        return [PagoReadSchema.model_validate(r) for r in rows]

    def create_pago(self, data: PagoCreateSchema) -> PagoReadSchema:
        pago = Pago(
            id=str(uuid.uuid4()),
            cliente_id=data.cliente_id,
            proveedor_id=data.proveedor_id,
            monto=data.monto,
            metodo=data.metodo,
            concepto=data.concepto,
            estado="confirmado",
        )
        self._db.add(pago)
        self._db.commit()
        self._db.refresh(pago)
        return PagoReadSchema.model_validate(pago)
