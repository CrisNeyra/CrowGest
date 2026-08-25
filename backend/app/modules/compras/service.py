"""Servicio del modulo compras."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.sequence_model import next_document_numero
from app.modules.compras.models import ComprobanteProveedor, OrdenCompra, RemitoCompra
from app.modules.compras.schemas import (
    ComprobanteProveedorCreateSchema,
    ComprobanteProveedorReadSchema,
    OrdenCompraCreateSchema,
    OrdenCompraReadSchema,
    RemitoCompraCreateSchema,
    RemitoCompraReadSchema,
)
from app.modules.inventario.service import InventarioService


class ComprasService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._inventario = InventarioService(db)

    def _next_numero(self, kind: str, prefix: str) -> str:
        return next_document_numero(self._db, kind, prefix)

    def list_ordenes(self) -> list[OrdenCompraReadSchema]:
        rows = self._db.scalars(select(OrdenCompra).order_by(OrdenCompra.created_at.desc())).all()
        return [OrdenCompraReadSchema.model_validate(r) for r in rows]

    def create_orden(self, data: OrdenCompraCreateSchema) -> OrdenCompraReadSchema:
        neto = sum((Decimal(str(i.subtotal)) for i in data.items), Decimal("0"))
        iva = (neto * Decimal("0.21")).quantize(Decimal("0.0001"))
        total = neto + iva
        orden = OrdenCompra(
            id=str(uuid.uuid4()),
            numero=self._next_numero("OC", "OC"),
            proveedor_id=data.proveedor_id,
            proveedor_nombre=data.proveedor_nombre,
            estado="pending",
            neto=neto,
            iva=iva,
            total=total,
            items=[i.model_dump(mode="json") for i in data.items],
            observaciones=data.observaciones,
        )
        self._db.add(orden)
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
        remito = RemitoCompra(
            id=str(uuid.uuid4()),
            numero=self._next_numero("RC", "RC"),
            orden_id=data.orden_id,
            proveedor_id=data.proveedor_id,
            total=data.total,
            items=[i.model_dump(mode="json") for i in data.items],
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
        comp = ComprobanteProveedor(
            id=str(uuid.uuid4()),
            numero=data.numero,
            proveedor_id=data.proveedor_id,
            tipo=data.tipo,
            total=data.total,
            saldo_pendiente=data.total,
            items=[i.model_dump(mode="json") for i in data.items],
            estado="pendiente",
        )
        self._db.add(comp)
        self._db.commit()
        self._db.refresh(comp)
        return ComprobanteProveedorReadSchema.model_validate(comp)
