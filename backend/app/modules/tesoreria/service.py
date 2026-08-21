"""Servicio del modulo tesoreria."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.modules.compras.models import ComprobanteProveedor
from app.modules.contabilidad.service import ContabilidadService
from app.modules.ctacte.service import apply_customer_saldo, apply_supplier_saldo
from app.modules.maestros.models import ImportacionBancaria
from app.modules.tesoreria.models import CuentaTesoreria, MovimientoTesoreria, Pago
from app.modules.tesoreria.schemas import (
    CuentaCreateSchema,
    CuentaReadSchema,
    ImportacionCreateSchema,
    ImportacionReadSchema,
    MovimientoCreateSchema,
    MovimientoReadSchema,
    PagoCreateSchema,
    PagoReadSchema,
)
from app.modules.ventas.models import Comprobante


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
        if data.tipo not in ("ingreso", "egreso"):
            raise bad_request("tipo debe ser ingreso o egreso", "MOVIMIENTO_TIPO")
        cuenta = self._db.get(CuentaTesoreria, data.cuenta_id)
        if cuenta is None:
            raise not_found("Cuenta no encontrada", "CUENTA_NOT_FOUND")
        delta = data.monto if data.tipo == "ingreso" else -data.monto
        cuenta.saldo = Decimal(str(cuenta.saldo)) + delta

        mov = MovimientoTesoreria(
            id=str(uuid.uuid4()),
            cuenta_id=data.cuenta_id,
            tipo=data.tipo,
            monto=data.monto,
            concepto=data.concepto,
            referencia=data.referencia,
            conciliado=False,
            anulado=False,
        )
        self._db.add(mov)
        ContabilidadService(self._db).post_movimiento_tesoreria(mov)
        self._db.commit()
        self._db.refresh(mov)
        return MovimientoReadSchema.model_validate(mov)

    def list_pagos(self) -> list[PagoReadSchema]:
        rows = self._db.scalars(select(Pago).order_by(Pago.created_at.desc())).all()
        return [PagoReadSchema.model_validate(r) for r in rows]

    def _apply_factura_saldo(self, comprobante_id: str, monto: Decimal, signo: int) -> None:
        try:
            cid = uuid.UUID(comprobante_id)
        except ValueError as exc:
            raise bad_request("comprobante_id invalido", "COMPROBANTE_ID") from exc
        comp = self._db.get(Comprobante, cid)
        if comp is None:
            raise not_found("Comprobante no encontrado", "COMPROBANTE_NOT_FOUND")
        nuevo = Decimal(str(comp.saldo_pendiente)) + (monto * signo)
        if nuevo < 0:
            raise bad_request("El pago supera el saldo del comprobante", "SALDO_EXCEDIDO")
        comp.saldo_pendiente = nuevo

    def _apply_comp_prov_saldo(self, comprobante_id: str, monto: Decimal, signo: int) -> None:
        comp = self._db.get(ComprobanteProveedor, comprobante_id)
        if comp is None:
            raise not_found("Comprobante proveedor no encontrado", "COMP_PROV_NOT_FOUND")
        nuevo = Decimal(str(comp.saldo_pendiente)) + (monto * signo)
        if nuevo < 0:
            raise bad_request("El pago supera el saldo del comprobante", "SALDO_EXCEDIDO")
        comp.saldo_pendiente = nuevo

    def create_pago(self, data: PagoCreateSchema) -> PagoReadSchema:
        has_cli = bool(data.cliente_id)
        has_prov = bool(data.proveedor_id)
        if has_cli == has_prov:
            raise bad_request("Indique cliente o proveedor, no ambos ni ninguno", "PAGO_PARTE")

        pago = Pago(
            id=str(uuid.uuid4()),
            cliente_id=data.cliente_id,
            proveedor_id=data.proveedor_id,
            comprobante_id=data.comprobante_id,
            comprobante_proveedor_id=data.comprobante_proveedor_id,
            monto=data.monto,
            metodo=data.metodo,
            concepto=data.concepto,
            estado="confirmado",
        )
        self._db.add(pago)
        if data.cliente_id:
            apply_customer_saldo(self._db, data.cliente_id, -data.monto)
            if data.comprobante_id:
                self._apply_factura_saldo(data.comprobante_id, data.monto, -1)
        if data.proveedor_id:
            apply_supplier_saldo(self._db, data.proveedor_id, -data.monto)
            if data.comprobante_proveedor_id:
                self._apply_comp_prov_saldo(data.comprobante_proveedor_id, data.monto, -1)
        ContabilidadService(self._db).post_pago(pago)
        self._db.commit()
        self._db.refresh(pago)
        return PagoReadSchema.model_validate(pago)

    def conciliar_movimiento(self, movimiento_id: str, conciliado: bool) -> MovimientoReadSchema:
        mov = self._db.get(MovimientoTesoreria, movimiento_id)
        if mov is None or mov.anulado:
            raise not_found("Movimiento no disponible", "MOVIMIENTO_NOT_FOUND")
        mov.conciliado = conciliado
        self._db.commit()
        self._db.refresh(mov)
        return MovimientoReadSchema.model_validate(mov)

    def anular_pago(self, pago_id: str) -> PagoReadSchema:
        pago = self._db.get(Pago, pago_id)
        if pago is None:
            raise not_found("Pago no encontrado", "PAGO_NOT_FOUND")
        if pago.estado == "anulado":
            raise bad_request("El pago ya esta anulado", "PAGO_ANULADO")
        pago.estado = "anulado"
        if pago.cliente_id:
            apply_customer_saldo(self._db, pago.cliente_id, pago.monto)
            if pago.comprobante_id:
                self._apply_factura_saldo(pago.comprobante_id, pago.monto, 1)
        if pago.proveedor_id:
            apply_supplier_saldo(self._db, pago.proveedor_id, pago.monto)
            if pago.comprobante_proveedor_id:
                self._apply_comp_prov_saldo(pago.comprobante_proveedor_id, pago.monto, 1)
        ContabilidadService(self._db).estornar("pago", pago.id)
        self._db.commit()
        self._db.refresh(pago)
        return PagoReadSchema.model_validate(pago)

    def list_importaciones(self) -> list[ImportacionReadSchema]:
        rows = self._db.scalars(
            select(ImportacionBancaria).order_by(ImportacionBancaria.created_at.desc())
        ).all()
        return [ImportacionReadSchema.model_validate(r) for r in rows]

    def create_importacion(self, data: ImportacionCreateSchema) -> ImportacionReadSchema:
        cuenta = self._db.get(CuentaTesoreria, data.cuenta_id)
        if cuenta is None:
            raise not_found("Cuenta no encontrada", "CUENTA_NOT_FOUND")
        seleccionadas = [
            row
            for row in data.rows
            if row.get("selected") and row.get("suggestedMovimientoId")
        ]
        for row in seleccionadas:
            mov_id = str(row.get("suggestedMovimientoId"))
            mov = self._db.get(MovimientoTesoreria, mov_id)
            if mov is None or mov.anulado or mov.conciliado:
                continue
            mov.conciliado = True
        imp = ImportacionBancaria(
            id=str(uuid.uuid4()),
            cuenta_id=data.cuenta_id,
            cuenta_nombre=cuenta.nombre,
            file_name=data.file_name,
            total_filas=len(data.rows),
            conciliadas=len(seleccionadas),
            rows=data.rows,
        )
        self._db.add(imp)
        self._db.commit()
        self._db.refresh(imp)
        return ImportacionReadSchema.model_validate(imp)

