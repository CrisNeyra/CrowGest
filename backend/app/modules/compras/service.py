"""Servicio del modulo compras."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import bad_request, conflict, not_found
from app.core.sequence_model import next_document_numero
from app.modules.compras.models import (
    ComprobanteProveedor,
    OrdenCompra,
    RemitoCompra,
    RemitoCompraComprobanteVinculo,
)
from app.modules.compras.schemas import (
    AnularComprobanteProveedorSchema,
    CompraLineaSchema,
    ComprobanteProveedorCreateSchema,
    ComprobanteProveedorReadSchema,
    ComprobanteProveedorUpdateSchema,
    OrdenCompraCreateSchema,
    OrdenCompraReadSchema,
    RemitoCompraCreateSchema,
    RemitoCompraReadSchema,
)
from app.modules.contabilidad.service import ContabilidadService
from app.modules.ctacte.service import apply_supplier_saldo
from app.modules.inventario.service import InventarioService
from app.modules.tesoreria.models import Pago
from app.modules.ventas.repository import VentasRepository

_Q = Decimal("0.0001")


def _money(value: object) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    return Decimal(str(value)).quantize(_Q)


def _producto_id(item: dict[str, Any]) -> str:
    return str(item.get("producto_id") or item.get("productoId") or "")


def _pendiente(item: dict[str, Any]) -> Decimal:
    return _money(_money(item.get("cantidad")) - _money(item.get("cantidad_recibida")))


def _estado_segun_recibido(items: list[dict[str, Any]]) -> str:
    pedido = sum((_money(item.get("cantidad")) for item in items), Decimal("0"))
    recibido = sum((_money(item.get("cantidad_recibida")) for item in items), Decimal("0"))
    if recibido <= 0:
        return "authorized"
    if recibido >= pedido:
        return "received"
    return "partial"


class ComprasService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._inventario = InventarioService(db)

    def _next_numero(self, column: object, prefix: str) -> str:
        return next_document_numero(self._db, prefix, prefix, column=column)

    def _audit(
        self,
        user: CurrentUser,
        action: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, object] | None = None,
    ) -> None:
        VentasRepository(self._db).add_audit(
            user_id=user.uid,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
        )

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
        rows = self._db.scalars(select(RemitoCompra).order_by(RemitoCompra.created_at.desc())).all()
        return [RemitoCompraReadSchema.model_validate(r) for r in rows]

    def _lock_orden(self, orden_id: str) -> OrdenCompra | None:
        stmt = select(OrdenCompra).where(OrdenCompra.id == orden_id)
        if self._db.get_bind().dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        return cast(OrdenCompra | None, self._db.scalar(stmt))

    def _pedido_de_recepcion(
        self, orden: OrdenCompra, data: RemitoCompraCreateSchema
    ) -> dict[str, Decimal]:
        items = list(orden.items or [])
        if not data.items:
            pedido: dict[str, Decimal] = {}
            for item in items:
                producto_id = _producto_id(item)
                pendiente = _pendiente(item)
                if producto_id and pendiente > 0:
                    pedido[producto_id] = _money(pedido.get(producto_id, Decimal("0")) + pendiente)
            if not pedido:
                raise conflict("La orden ya fue recibida", "OC_ALREADY_RECEIVED")
            return pedido

        solicitado: dict[str, Decimal] = {}
        for linea in data.items:
            solicitado[linea.producto_id] = _money(
                solicitado.get(linea.producto_id, Decimal("0")) + linea.cantidad
            )
        conocidos = {_producto_id(item) for item in items}
        for producto_id, cantidad in solicitado.items():
            if producto_id not in conocidos:
                raise bad_request(
                    "El producto no pertenece a la orden",
                    "RECEPCION_ITEM_AJENO",
                )
            pendiente = sum(
                (_pendiente(item) for item in items if _producto_id(item) == producto_id),
                Decimal("0"),
            )
            if cantidad > pendiente:
                raise bad_request(
                    "La cantidad supera lo pendiente de la orden",
                    "RECEPCION_CANTIDAD_EXCEDE",
                )
        return solicitado

    def _aplicar_recepcion(
        self, orden: OrdenCompra, pedido: dict[str, Decimal]
    ) -> tuple[list[dict[str, Any]], Decimal]:
        restante = dict(pedido)
        actualizados: list[dict[str, Any]] = []
        recibidos: list[dict[str, Any]] = []
        total = Decimal("0")
        for raw in orden.items or []:
            item = dict(raw)
            producto_id = _producto_id(item)
            tomar = min(_pendiente(item), restante.get(producto_id, Decimal("0")))
            if tomar > 0:
                precio = _money(item.get("precio_unitario"))
                subtotal = _money(tomar * precio)
                item["cantidad_recibida"] = str(
                    _money(_money(item.get("cantidad_recibida")) + tomar)
                )
                restante[producto_id] = _money(restante.get(producto_id, Decimal("0")) - tomar)
                recibidos.append(
                    {
                        "producto_id": producto_id,
                        "cantidad": str(tomar),
                        "precio_unitario": str(precio),
                        "subtotal": str(subtotal),
                        "nombre": item.get("nombre"),
                    }
                )
                total += subtotal
            actualizados.append(item)
        orden.items = actualizados
        return recibidos, _money(total)

    def _revertir_cantidades(self, orden: OrdenCompra, remito_items: list[dict[str, Any]]) -> None:
        restante: dict[str, Decimal] = {}
        for item in remito_items:
            producto_id = _producto_id(item)
            if not producto_id:
                continue
            restante[producto_id] = _money(
                restante.get(producto_id, Decimal("0")) + _money(item.get("cantidad"))
            )
        actualizados: list[dict[str, Any]] = []
        for raw in orden.items or []:
            item = dict(raw)
            producto_id = _producto_id(item)
            devolver = min(
                _money(item.get("cantidad_recibida")), restante.get(producto_id, Decimal("0"))
            )
            if devolver > 0:
                item["cantidad_recibida"] = str(
                    _money(_money(item.get("cantidad_recibida")) - devolver)
                )
                restante[producto_id] = _money(restante.get(producto_id, Decimal("0")) - devolver)
            actualizados.append(item)
        orden.items = actualizados
        orden.estado = _estado_segun_recibido(actualizados)

    def create_remito_compra(
        self, data: RemitoCompraCreateSchema, user: CurrentUser
    ) -> RemitoCompraReadSchema:
        orden = self._lock_orden(data.orden_id)
        if orden is None:
            raise not_found("Orden no encontrada", "OC_NOT_FOUND")
        if orden.estado == "received":
            raise conflict("La orden ya fue recibida", "OC_ALREADY_RECEIVED")
        if orden.estado not in ("authorized", "partial"):
            raise conflict("La orden debe estar autorizada", "OC_NOT_AUTHORIZED")
        if data.proveedor_id != orden.proveedor_id:
            raise bad_request("El proveedor no coincide con la OC", "PROVEEDOR_MISMATCH")

        pedido = self._pedido_de_recepcion(orden, data)
        recibidos, total = self._aplicar_recepcion(orden, pedido)
        orden.estado = _estado_segun_recibido(list(orden.items or []))
        remito = RemitoCompra(
            id=str(uuid.uuid4()),
            numero=self._next_numero(RemitoCompra.numero, "RC"),
            orden_id=orden.id,
            proveedor_id=orden.proveedor_id,
            total=total,
            items=recibidos,
            numero_proveedor=data.numero_proveedor,
            fecha_proveedor=data.fecha_proveedor,
            observaciones=data.observaciones,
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
        self._audit(
            user,
            "remito_compra.recibido",
            "remito_compra",
            remito.id,
            {"orden_id": orden.id, "total": str(total), "estado": orden.estado},
        )
        self._db.commit()
        self._db.refresh(remito)
        return RemitoCompraReadSchema.model_validate(remito)

    def anular_remito_compra(
        self, remito_id: str, user: CurrentUser, motivo: str | None = None
    ) -> RemitoCompraReadSchema:
        remito = self._db.get(RemitoCompra, remito_id)
        if remito is None:
            raise not_found("Remito de compra no encontrado", "REMITO_COMPRA_NOT_FOUND")
        if remito.estado == "anulado":
            raise conflict("El remito de compra ya esta anulado", "REMITO_COMPRA_ANULADO")
        if self._vinculo_activo_de_remito(remito_id) is not None:
            raise conflict(
                "El remito está imputado a un comprobante de proveedor",
                "REMITO_COMPRA_IMPUTADO",
            )
        self._inventario.apply_items_stock_delta(
            items=list(remito.items or []),
            signo=-1,
            tipo="anulacion_compra",
            user_id=user.uid,
            referencia_tipo="remito_compra",
            referencia_id=remito.id,
            motivo=motivo or "Anulacion de remito de compra",
            commit=False,
        )
        remito.estado = "anulado"
        orden = self._lock_orden(remito.orden_id)
        if orden is not None:
            self._revertir_cantidades(orden, list(remito.items or []))
        self._audit(
            user,
            "remito_compra.anulado",
            "remito_compra",
            remito.id,
            {"orden_id": remito.orden_id, "estado_orden": None if orden is None else orden.estado},
        )
        self._db.commit()
        self._db.refresh(remito)
        return RemitoCompraReadSchema.model_validate(remito)

    def _vinculo_activo_de_remito(self, remito_id: str) -> RemitoCompraComprobanteVinculo | None:
        stmt = select(RemitoCompraComprobanteVinculo).where(
            RemitoCompraComprobanteVinculo.remito_id == remito_id,
            RemitoCompraComprobanteVinculo.activo.is_(True),
        )
        return cast(RemitoCompraComprobanteVinculo | None, self._db.scalar(stmt))

    def _lock_remito(self, remito_id: str) -> RemitoCompra | None:
        stmt = select(RemitoCompra).where(RemitoCompra.id == remito_id)
        if self._db.get_bind().dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        return cast(RemitoCompra | None, self._db.scalar(stmt))

    def _imputar_remitos(
        self, comprobante_id: str, proveedor_id: str, remito_ids: list[str]
    ) -> list[str]:
        unicos = list(dict.fromkeys(remito_ids))
        for remito_id in unicos:
            remito = self._lock_remito(remito_id)
            if remito is None:
                raise not_found("Remito de compra no encontrado", "REMITO_COMPRA_NOT_FOUND")
            if remito.estado != "emitido":
                raise conflict(
                    "Solo se imputan remitos emitidos",
                    "REMITO_COMPRA_NO_IMPUTABLE",
                )
            if remito.proveedor_id != proveedor_id:
                raise bad_request("El proveedor no coincide con el remito", "PROVEEDOR_MISMATCH")
            if self._vinculo_activo_de_remito(remito_id) is not None:
                raise conflict("El remito ya está imputado", "REMITO_YA_IMPUTADO")
            self._db.add(
                RemitoCompraComprobanteVinculo(
                    id=str(uuid.uuid4()),
                    remito_id=remito_id,
                    comprobante_id=comprobante_id,
                    activo=True,
                )
            )
        return unicos

    def _leer_comprobante(self, comp: ComprobanteProveedor) -> ComprobanteProveedorReadSchema:
        schema = ComprobanteProveedorReadSchema.model_validate(comp)
        vinculos = self._db.scalars(
            select(RemitoCompraComprobanteVinculo).where(
                RemitoCompraComprobanteVinculo.comprobante_id == comp.id,
                RemitoCompraComprobanteVinculo.activo.is_(True),
            )
        ).all()
        remito_ids = [v.remito_id for v in vinculos]
        orden_ids: list[str] = []
        if remito_ids:
            remitos = self._db.scalars(
                select(RemitoCompra).where(RemitoCompra.id.in_(remito_ids))
            ).all()
            orden_ids = sorted({remito.orden_id for remito in remitos})
        return schema.model_copy(update={"remito_ids": remito_ids, "orden_ids": orden_ids})

    def list_comprobantes_proveedor(self) -> list[ComprobanteProveedorReadSchema]:
        rows = self._db.scalars(
            select(ComprobanteProveedor).order_by(ComprobanteProveedor.created_at.desc())
        ).all()
        return [self._leer_comprobante(row) for row in rows]

    def create_comprobante_proveedor(
        self, data: ComprobanteProveedorCreateSchema, user: CurrentUser
    ) -> ComprobanteProveedorReadSchema:
        if data.items:
            total = sum((self._line_subtotal(i) for i in data.items), Decimal("0"))
            items = [
                {**i.model_dump(mode="json"), "subtotal": str(self._line_subtotal(i))}
                for i in data.items
            ]
        elif data.total > 0:
            total = data.total
            items = []
        else:
            raise bad_request("El comprobante no tiene importe", "COMPROBANTE_VACIO")
        comp = ComprobanteProveedor(
            id=str(uuid.uuid4()),
            numero=data.numero,
            proveedor_id=data.proveedor_id,
            tipo=data.tipo,
            total=total,
            saldo_pendiente=total,
            items=items,
            estado="pendiente",
            observaciones=data.observaciones,
            fecha_emision=data.fecha_emision,
            fecha_vencimiento=data.fecha_vencimiento,
        )
        self._db.add(comp)
        remito_ids = self._imputar_remitos(comp.id, data.proveedor_id, data.remito_ids)
        apply_supplier_saldo(self._db, data.proveedor_id, total)
        ContabilidadService(self._db).post_comprobante_compra(comp)
        self._audit(
            user,
            "comprobante_proveedor.creado",
            "comprobante_proveedor",
            comp.id,
            {"total": str(total), "numero": data.numero, "remito_ids": remito_ids},
        )
        self._db.commit()
        self._db.refresh(comp)
        return self._leer_comprobante(comp)

    def update_comprobante_proveedor(
        self, comprobante_id: str, data: ComprobanteProveedorUpdateSchema, user: CurrentUser
    ) -> ComprobanteProveedorReadSchema:
        comp = self._db.get(ComprobanteProveedor, comprobante_id)
        if comp is None:
            raise not_found("Comprobante de proveedor no encontrado", "COMPROBANTE_NOT_FOUND")
        if comp.estado == "anulado":
            raise conflict("El comprobante está anulado", "COMPROBANTE_ANULADO")
        if data.numero is not None and data.numero != comp.numero:
            duplicado = self._db.scalar(
                select(ComprobanteProveedor.id).where(
                    ComprobanteProveedor.proveedor_id == comp.proveedor_id,
                    ComprobanteProveedor.numero == data.numero,
                    ComprobanteProveedor.id != comp.id,
                )
            )
            if duplicado is not None:
                raise conflict("Ese número ya existe para el proveedor", "NUMERO_DUPLICADO")
            comp.numero = data.numero
        if data.observaciones is not None:
            comp.observaciones = data.observaciones
        if data.fecha_emision is not None:
            comp.fecha_emision = data.fecha_emision
        if data.fecha_vencimiento is not None:
            comp.fecha_vencimiento = data.fecha_vencimiento
        self._audit(
            user,
            "comprobante_proveedor.actualizado",
            "comprobante_proveedor",
            comp.id,
            {"numero": comp.numero},
        )
        self._db.commit()
        self._db.refresh(comp)
        return self._leer_comprobante(comp)

    def anular_comprobante_proveedor(
        self, comprobante_id: str, data: AnularComprobanteProveedorSchema, user: CurrentUser
    ) -> ComprobanteProveedorReadSchema:
        comp = self._db.get(ComprobanteProveedor, comprobante_id)
        if comp is None:
            raise not_found("Comprobante de proveedor no encontrado", "COMPROBANTE_NOT_FOUND")
        if comp.estado == "anulado":
            raise conflict("El comprobante ya está anulado", "COMPROBANTE_ANULADO")
        vinculo = self._db.scalar(
            select(RemitoCompraComprobanteVinculo.id).where(
                RemitoCompraComprobanteVinculo.comprobante_id == comp.id,
                RemitoCompraComprobanteVinculo.activo.is_(True),
            )
        )
        if vinculo is not None:
            raise conflict(
                "El comprobante imputa un remito. Anulá el remito para revertir el stock",
                "COMPROBANTE_IMPUTADO",
            )
        if self._tiene_pagos(comp.id):
            raise conflict("No se puede anular un comprobante con pagos", "COMPROBANTE_CON_PAGOS")
        apply_supplier_saldo(
            self._db, comp.proveedor_id, -comp.total, concepto="comprobante_anulado"
        )
        ContabilidadService(self._db).estornar("comprobante_compra", comp.id, user.uid)
        comp.estado = "anulado"
        comp.saldo_pendiente = Decimal("0")
        self._audit(
            user,
            "comprobante_proveedor.anulado",
            "comprobante_proveedor",
            comp.id,
            {"motivo": data.motivo, "total": str(comp.total)},
        )
        self._db.commit()
        self._db.refresh(comp)
        return self._leer_comprobante(comp)

    def _tiene_pagos(self, comprobante_id: str) -> bool:
        pago = self._db.scalar(
            select(Pago.id).where(
                Pago.comprobante_proveedor_id == comprobante_id,
                Pago.estado != "anulado",
            )
        )
        return pago is not None
