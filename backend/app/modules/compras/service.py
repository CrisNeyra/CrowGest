"""Servicio del modulo compras."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import bad_request, conflict, not_found
from app.core.numbering import next_prefixed_number
from app.modules.compras.models import ComprobanteProveedor, OrdenCompra, RemitoCompra
from app.modules.compras.schemas import (
    CompraLineaSchema,
    ComprobanteProveedorCreateSchema,
    ComprobanteProveedorReadSchema,
    OrdenCompraCreateSchema,
    OrdenCompraReadSchema,
    RemitoCompraCreateSchema,
    RemitoCompraReadSchema,
)
from app.modules.contabilidad.service import ContabilidadService
from app.modules.ctacte.service import apply_supplier_saldo
from app.modules.inventario.service import InventarioService


class ComprasService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._inventario = InventarioService(db)

    def _next_numero(self, column: object, prefix: str) -> str:
        return next_prefixed_number(self._db, column, prefix)

    def _line_subtotal(self, item: CompraLineaSchema) -> Decimal:
        return (item.cantidad * item.precio_unitario).quantize(Decimal("0.0001"))

    def list_ordenes(self) -> list[OrdenCompraReadSchema]:
        rows = self._db.scalars(select(OrdenCompra).order_by(OrdenCompra.created_at.desc())).all()
        return [OrdenCompraReadSchema.model_validate(r) for r in rows]

    def create_orden(self, data: OrdenCompraCreateSchema) -> OrdenCompraReadSchema:
        neto = sum((self._line_subtotal(i) for i in data.items), Decimal("0"))
        iva = (neto * Decimal("0.21")).quantize(Decimal("0.0001"))
        total = neto + iva
        orden = OrdenCompra(
            id=str(uuid.uuid4()),
            numero=self._next_numero(OrdenCompra.numero, "OC"),
            proveedor_id=data.proveedor_id,
            proveedor_nombre=data.proveedor_nombre,
            estado="pending",
            neto=neto,
            iva=iva,
            total=total,
            items=[
                {**i.model_dump(mode="json"), "subtotal": str(self._line_subtotal(i))}
                for i in data.items
            ],
            observaciones=data.observaciones,
        )
        self._db.add(orden)
        self._db.commit()
        self._db.refresh(orden)
        return OrdenCompraReadSchema.model_validate(orden)

    def autorizar_orden(self, orden_id: str) -> OrdenCompraReadSchema:
        orden = self._db.get(OrdenCompra, orden_id)
        if orden is None:
            raise not_found("Orden no encontrada", "OC_NOT_FOUND")
        if orden.estado != "pending":
            raise conflict("Solo se pueden autorizar ordenes pendientes", "OC_INVALID_STATE")
        orden.estado = "authorized"
        self._db.commit()
        self._db.refresh(orden)
        return OrdenCompraReadSchema.model_validate(orden)

    def cancelar_orden(self, orden_id: str) -> OrdenCompraReadSchema:
        orden = self._db.get(OrdenCompra, orden_id)
        if orden is None:
            raise not_found("Orden no encontrada", "OC_NOT_FOUND")
        if orden.estado != "pending":
            raise conflict("Solo se pueden cancelar ordenes pendientes", "OC_INVALID_STATE")
        orden.estado = "cancelled"
        self._db.commit()
        self._db.refresh(orden)
        return OrdenCompraReadSchema.model_validate(orden)

    def list_remitos_compra(self) -> list[RemitoCompraReadSchema]:
        rows = self._db.scalars(
            select(RemitoCompra).order_by(RemitoCompra.created_at.desc())
        ).all()
        return [RemitoCompraReadSchema.model_validate(r) for r in rows]

    def create_remito_compra(
        self, data: RemitoCompraCreateSchema, user: CurrentUser
    ) -> RemitoCompraReadSchema:
        orden = self._db.get(OrdenCompra, data.orden_id)
        if orden is None:
            raise not_found("Orden no encontrada", "OC_NOT_FOUND")
        if orden.estado != "authorized":
            raise conflict("La orden debe estar autorizada", "OC_NOT_AUTHORIZED")
        if data.proveedor_id != orden.proveedor_id:
            raise bad_request("El proveedor no coincide con la OC", "PROVEEDOR_MISMATCH")

        items = list(orden.items or [])
        total = Decimal(str(orden.total))
        remito = RemitoCompra(
            id=str(uuid.uuid4()),
            numero=self._next_numero(RemitoCompra.numero, "RC"),
            orden_id=orden.id,
            proveedor_id=orden.proveedor_id,
            total=total,
            items=items,
            estado="emitido",
        )
        self._db.add(remito)

        self._inventario.apply_items_stock_delta(
            items=remito.items,
            signo=1,
            tipo="recepcion_compra",
            user_id=user.uid,
            referencia_tipo="remito_compra",
            referencia_id=remito.id,
            motivo=f"Recepcion compra {remito.numero}",
            commit=False,
        )

        self._db.commit()
        self._db.refresh(remito)
        return RemitoCompraReadSchema.model_validate(remito)

    def list_comprobantes_proveedor(self) -> list[ComprobanteProveedorReadSchema]:
        rows = self._db.scalars(
            select(ComprobanteProveedor).order_by(ComprobanteProveedor.created_at.desc())
        ).all()
        return [ComprobanteProveedorReadSchema.model_validate(r) for r in rows]

    def create_comprobante_proveedor(
        self, data: ComprobanteProveedorCreateSchema
    ) -> ComprobanteProveedorReadSchema:
        total = sum((self._line_subtotal(i) for i in data.items), Decimal("0"))
        comp = ComprobanteProveedor(
            id=str(uuid.uuid4()),
            numero=data.numero,
            proveedor_id=data.proveedor_id,
            tipo=data.tipo,
            total=total,
            saldo_pendiente=total,
            items=[
                {**i.model_dump(mode="json"), "subtotal": str(self._line_subtotal(i))}
                for i in data.items
            ],
            estado="pendiente",
        )
        self._db.add(comp)
        apply_supplier_saldo(self._db, data.proveedor_id, total)
        ContabilidadService(self._db).post_comprobante_compra(comp)
        self._db.commit()
        self._db.refresh(comp)
        return ComprobanteProveedorReadSchema.model_validate(comp)
