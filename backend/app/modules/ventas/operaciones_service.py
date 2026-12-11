"""Servicio de presupuestos, pedidos y remitos CRUD."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import bad_request, conflict, forbidden, not_found
from app.core.rbac import has_permission
from app.core.sequence_model import next_document_numero
from app.modules.inventario.service import InventarioService
from app.modules.ventas.models import EstadoRemito, Remito
from app.modules.ventas.operaciones_models import Pedido, Presupuesto
from app.modules.ventas.operaciones_schemas import (
    DocumentoLineaSchema,
    PedidoCreateSchema,
    PedidoReadSchema,
    PresupuestoCreateSchema,
    PresupuestoReadSchema,
    RemitoCreateSchema,
    RemitoReadSchema,
    VentaMostradorReadSchema,
)
from app.modules.ventas.repository import VentasRepository


class VentasOperacionesService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = VentasRepository(db)
        self._inventario = InventarioService(db)

    def _next_numero(self, column: object, prefix: str) -> str:
        return next_document_numero(self._db, prefix, prefix, column=column)

    def _line_subtotal(self, item: DocumentoLineaSchema) -> Decimal:
        return (item.cantidad * item.precio_unitario).quantize(Decimal("0.0001"))

    def _sum_items(self, items: list[DocumentoLineaSchema]) -> Decimal:
        return sum((self._line_subtotal(i) for i in items), Decimal("0"))

    def _document_total(
        self, items: list[DocumentoLineaSchema], metadata: dict[str, object] | None
    ) -> Decimal:
        bruto = self._sum_items(items)
        if not metadata:
            return bruto
        desc_cond = Decimal(str(metadata.get("descuentoCondicion") or 0))
        recargo = Decimal(str(metadata.get("recargoCondicion") or 0))
        desc_bon = Decimal(str(metadata.get("descuentoBonificacion") or 0))
        total = bruto - desc_cond + recargo - desc_bon
        return total if total > 0 else Decimal("0")

    def _items_to_json(self, items: list[DocumentoLineaSchema]) -> list[dict[str, object]]:
        dumped: list[dict[str, object]] = []
        for item in items:
            row = item.model_dump(mode="json")
            row["subtotal"] = str(self._line_subtotal(item))
            dumped.append(row)
        return dumped

    def _cantidades_en_pedidos(self, pedidos: list[Pedido]) -> dict[str, Decimal]:
        totales: dict[str, Decimal] = {}
        for pedido in pedidos:
            for raw in pedido.items or []:
                if not isinstance(raw, dict):
                    continue
                producto_id = str(raw.get("producto_id") or raw.get("productoId") or "")
                if not producto_id:
                    continue
                qty = Decimal(str(raw.get("cantidad") or 0))
                totales[producto_id] = totales.get(producto_id, Decimal("0")) + qty
        return totales

    def _assert_cantidades_del_pedido(
        self, pedidos: list[Pedido], items: list[DocumentoLineaSchema]
    ) -> None:
        disponibles = self._cantidades_en_pedidos(pedidos)
        pedidas: dict[str, Decimal] = {}
        for line in items:
            pedidas[line.producto_id] = pedidas.get(line.producto_id, Decimal("0")) + Decimal(
                str(line.cantidad)
            )
        for producto_id, qty in pedidas.items():
            tope = disponibles.get(producto_id)
            if tope is None:
                raise bad_request(
                    "El producto no está en los pedidos vinculados",
                    "REMITO_ITEM_AJENO",
                )
            if qty > tope:
                raise bad_request(
                    "La cantidad supera lo autorizado en el pedido",
                    "REMITO_CANTIDAD_EXCEDE",
                )

    def _remito_to_read(self, remito: Remito) -> RemitoReadSchema:
        return RemitoReadSchema(
            id=str(remito.id),
            numero=remito.numero,
            pedido_id=remito.pedido_id,
            pedido_numero=remito.pedido_numero,
            pedido_ids=remito.pedido_ids,
            cliente_id=remito.cliente_id,
            total=remito.total,
            items=remito.items,
            observaciones=remito.observaciones,
            estado=remito.estado,
            stock_revertido=remito.stock_revertido,
            factura_ids=[
                str(v.comprobante_id) for v in self._repo.vinculos_activos_por_remito(remito.id)
            ],
            fecha_emision=remito.fecha_emision,
            created_at=remito.created_at,
        )

    def list_presupuestos(self) -> list[PresupuestoReadSchema]:
        rows = self._db.scalars(
            select(Presupuesto).order_by(Presupuesto.created_at.desc()).limit(200)
        ).all()
        return [PresupuestoReadSchema.model_validate(r) for r in rows]

    def create_presupuesto(self, data: PresupuestoCreateSchema) -> PresupuestoReadSchema:
        presupuesto = Presupuesto(
            id=str(uuid.uuid4()),
            numero=self._next_numero(Presupuesto.numero, "PRE"),
            cliente_id=data.cliente_id,
            cliente_nombre=data.cliente_nombre,
            estado="vigente",
            total=self._document_total(data.items, data.metadata),
            items=self._items_to_json(data.items),
            observaciones=data.observaciones,
            metadata_=data.metadata,
        )
        self._db.add(presupuesto)
        self._db.commit()
        self._db.refresh(presupuesto)
        return PresupuestoReadSchema.model_validate(presupuesto)

    def anular_presupuesto(self, presupuesto_id: str) -> PresupuestoReadSchema:
        presupuesto = self._db.get(Presupuesto, presupuesto_id)
        if presupuesto is None:
            raise not_found("Presupuesto no encontrado", "BUDGET_NOT_FOUND")
        if presupuesto.estado != "vigente":
            raise conflict("Solo presupuestos vigentes pueden anularse", "BUDGET_NOT_ACTIVE")
        presupuesto.estado = "anulado"
        self._db.commit()
        self._db.refresh(presupuesto)
        return PresupuestoReadSchema.model_validate(presupuesto)

    def convertir_presupuesto_a_pedido(
        self, presupuesto_id: str, user: CurrentUser
    ) -> PedidoReadSchema:
        presupuesto = self._db.get(Presupuesto, presupuesto_id)
        if presupuesto is None:
            raise not_found("Presupuesto no encontrado", "BUDGET_NOT_FOUND")
        if presupuesto.estado != "vigente":
            raise conflict("El presupuesto no está disponible para convertir", "BUDGET_NOT_ACTIVE")

        pedido = Pedido(
            id=str(uuid.uuid4()),
            numero=self._next_numero(Pedido.numero, "PED"),
            cliente_id=presupuesto.cliente_id,
            cliente_nombre=presupuesto.cliente_nombre,
            presupuesto_id=presupuesto.id,
            presupuesto_numero=presupuesto.numero,
            estado="pending",
            total=presupuesto.total,
            items=presupuesto.items,
            observaciones=presupuesto.observaciones,
            metadata_=presupuesto.metadata_,
        )
        presupuesto.estado = "convertido"
        presupuesto.pedido_id = pedido.id
        self._db.add(pedido)
        self._repo.add_audit(
            user_id=user.uid,
            action="presupuesto.convertido",
            entity_type="presupuesto",
            entity_id=presupuesto_id,
            payload={"pedido_id": pedido.id},
        )
        self._db.commit()
        self._db.refresh(pedido)
        return PedidoReadSchema.model_validate(pedido)

    def list_pedidos(self) -> list[PedidoReadSchema]:
        rows = self._db.scalars(
            select(Pedido).order_by(Pedido.created_at.desc()).limit(200)
        ).all()
        return [PedidoReadSchema.model_validate(r) for r in rows]

    def create_pedido(self, data: PedidoCreateSchema) -> PedidoReadSchema:
        pedido = Pedido(
            id=str(uuid.uuid4()),
            numero=self._next_numero(Pedido.numero, "PED"),
            cliente_id=data.cliente_id,
            cliente_nombre=data.cliente_nombre,
            presupuesto_id=data.presupuesto_id,
            presupuesto_numero=data.presupuesto_numero,
            estado="pending",
            total=self._document_total(data.items, data.metadata),
            items=self._items_to_json(data.items),
            observaciones=data.observaciones,
            metadata_=data.metadata,
        )
        self._db.add(pedido)
        self._db.commit()
        self._db.refresh(pedido)
        return PedidoReadSchema.model_validate(pedido)

    def autorizar_pedido(self, pedido_id: str, user: CurrentUser) -> PedidoReadSchema:
        pedido = self._db.get(Pedido, pedido_id)
        if pedido is None:
            raise not_found("Pedido no encontrado", "ORDER_NOT_FOUND")
        if pedido.estado != "pending":
            raise conflict("Solo pedidos pendientes pueden autorizarse", "ORDER_NOT_PENDING")
        if not has_permission(user.permissions, "orders:authorize"):
            raise forbidden("Sin permiso orders:authorize", "FORBIDDEN")
        pedido.estado = "authorized"
        pedido.fecha_autorizacion = datetime.now(UTC)
        self._repo.add_audit(
            user_id=user.uid,
            action="authorize",
            entity_type="pedido",
            entity_id=pedido_id,
        )
        self._db.commit()
        self._db.refresh(pedido)
        return PedidoReadSchema.model_validate(pedido)

    def cancelar_pedido(self, pedido_id: str, user: CurrentUser) -> PedidoReadSchema:
        pedido = self._db.get(Pedido, pedido_id)
        if pedido is None:
            raise not_found("Pedido no encontrado", "ORDER_NOT_FOUND")
        if pedido.estado != "pending":
            raise conflict("Solo pedidos pendientes pueden cancelarse", "ORDER_NOT_PENDING")
        pedido.estado = "cancelled"
        self._repo.add_audit(
            user_id=user.uid,
            action="orders.cancel",
            entity_type="pedido",
            entity_id=pedido_id,
        )
        self._db.commit()
        self._db.refresh(pedido)
        return PedidoReadSchema.model_validate(pedido)

    def list_remitos(self) -> list[RemitoReadSchema]:
        rows = self._db.scalars(select(Remito).order_by(Remito.created_at.desc()).limit(200)).all()
        return [self._remito_to_read(r) for r in rows]

    def create_remito(self, data: RemitoCreateSchema, user: CurrentUser) -> RemitoReadSchema:
        pedido_ids: list[str] = list(data.pedido_ids)
        if data.pedido_id and data.pedido_id not in pedido_ids:
            pedido_ids.insert(0, data.pedido_id)
        if not pedido_ids:
            raise bad_request("Debe vincular al menos un pedido", "REMITO_SIN_PEDIDOS")

        pedidos: list[Pedido] = []
        for pid in pedido_ids:
            pedido = self._db.get(Pedido, pid)
            if pedido is None:
                raise not_found("Pedido no encontrado", "ORDER_NOT_FOUND")
            if pedido.estado not in ("authorized", "invoiced"):
                raise conflict("El pedido debe estar autorizado", "ORDER_NOT_AUTHORIZED")
            if pedido.remito_id:
                raise conflict("Este pedido ya tiene un remito emitido", "REMITO_EXISTS")
            if pedido.cliente_id != data.cliente_id:
                raise conflict(
                    "Todos los pedidos deben ser del mismo cliente",
                    "REMITO_CLIENTE_MISMATCH",
                )
            pedidos.append(pedido)

        self._assert_cantidades_del_pedido(pedidos, data.items)

        for line in data.items:
            product = self._inventario._maestros.get_product(line.producto_id)
            if product is None:
                raise not_found("Producto no encontrado", "PRODUCT_NOT_FOUND")
            if Decimal(str(product.stock or 0)) < Decimal(str(line.cantidad)):
                raise bad_request(
                    f"Stock insuficiente para {product.nombre}",
                    "INSUFFICIENT_STOCK",
                )

        fecha = data.fecha or datetime.now(UTC)
        numeros = ", ".join(p.numero for p in pedidos)
        items_json = self._items_to_json(data.items)
        total = sum((Decimal(str(row["subtotal"])) for row in items_json), Decimal("0"))
        remito = Remito(
            id=uuid.uuid4(),
            numero=self._next_numero(Remito.numero, "REM"),
            pedido_id=pedidos[0].id,
            pedido_numero=numeros,
            pedido_ids=pedido_ids,
            cliente_id=data.cliente_id,
            total=total,
            items=items_json,
            observaciones=data.observaciones,
            fecha_emision=fecha,
        )
        self._db.add(remito)

        self._inventario.apply_items_stock_delta(
            items=items_json,
            signo=-1,
            tipo="remito_venta",
            user_id=user.uid,
            referencia_tipo="remito",
            referencia_id=str(remito.id),
            motivo=f"Remito {remito.numero}",
            commit=False,
        )

        for pedido in pedidos:
            pedido.remito_id = str(remito.id)

        self._repo.add_audit(
            user_id=user.uid,
            action="create",
            entity_type="remito",
            entity_id=str(remito.id),
        )
        self._db.commit()
        self._db.refresh(remito)
        return self._remito_to_read(remito)

    def anular_remito(
        self, remito_id: str, user: CurrentUser, motivo: str | None = None
    ) -> RemitoReadSchema:
        try:
            rid = uuid.UUID(remito_id)
        except ValueError as exc:
            raise not_found("Remito no encontrado", "REMITO_NOT_FOUND") from exc
        remito = self._repo.get_remito(rid)
        if remito is None:
            raise not_found("Remito no encontrado", "REMITO_NOT_FOUND")
        if remito.estado != EstadoRemito.EMITIDO.value:
            raise conflict("Solo remitos emitidos pueden anularse", "REMITO_INVALID")
        if not remito.stock_revertido:
            self._inventario.revertir_remito_stock(
                items=list(remito.items or []),
                remito_id=str(remito.id),
                user_id=user.uid,
                motivo=motivo or "Anulacion de remito",
                commit=False,
            )
            remito.stock_revertido = True
        remito.estado = EstadoRemito.ANULADO.value
        pedido_ids = list(remito.pedido_ids or [])
        if remito.pedido_id not in pedido_ids:
            pedido_ids.append(remito.pedido_id)
        for pedido_id in pedido_ids:
            pedido = self._db.get(Pedido, pedido_id)
            if pedido is not None and pedido.remito_id == str(remito.id):
                pedido.remito_id = None
        self._repo.add_audit(
            user_id=user.uid,
            action="remito.anulado",
            entity_type="remito",
            entity_id=str(remito.id),
            motivo=motivo,
        )
        self._db.commit()
        self._db.refresh(remito)
        return self._remito_to_read(remito)

    def list_ventas_mostrador(self) -> list[VentaMostradorReadSchema]:
        from app.modules.maestros.models import VentaMostrador  # noqa: PLC0415

        rows = self._db.scalars(
            select(VentaMostrador).order_by(VentaMostrador.created_at.desc())
        ).all()
        return [VentaMostradorReadSchema.model_validate(r) for r in rows]

    def create_venta_mostrador(
        self, data: PedidoCreateSchema, user: CurrentUser
    ) -> VentaMostradorReadSchema:
        from app.modules.maestros.models import Customer, VentaMostrador  # noqa: PLC0415

        customer = self._db.get(Customer, data.cliente_id)
        cliente_nombre = data.cliente_nombre or (customer.nombre if customer else None)
        pedido = Pedido(
            id=str(uuid.uuid4()),
            numero=self._next_numero(Pedido.numero, "PED"),
            cliente_id=data.cliente_id,
            cliente_nombre=cliente_nombre,
            estado="authorized",
            total=self._sum_items(data.items),
            items=self._items_to_json(data.items),
            observaciones=data.observaciones,
            metadata_={"canal": "mostrador", **(data.metadata or {})},
            fecha_autorizacion=datetime.now(UTC),
        )
        self._db.add(pedido)
        self._db.flush()

        remito = Remito(
            id=uuid.uuid4(),
            numero=self._next_numero(Remito.numero, "REM"),
            pedido_id=pedido.id,
            pedido_numero=pedido.numero,
            cliente_id=pedido.cliente_id,
            total=pedido.total,
            items=list(pedido.items or []),
            observaciones=data.observaciones,
        )
        self._db.add(remito)
        self._inventario.apply_items_stock_delta(
            items=remito.items,
            signo=-1,
            tipo="venta_mostrador",
            user_id=user.uid,
            referencia_tipo="venta_mostrador",
            referencia_id=str(remito.id),
            motivo=f"Mostrador {pedido.numero}",
            commit=False,
        )
        pedido.remito_id = str(remito.id)

        venta = VentaMostrador(
            id=str(uuid.uuid4()),
            numero=self._next_numero(VentaMostrador.numero, "V"),
            cliente_id=data.cliente_id,
            total=pedido.total,
            items=list(pedido.items or []),
            pedido_id=pedido.id,
            remito_id=str(remito.id),
            estado="completada",
        )
        self._db.add(venta)
        self._repo.add_audit(
            user_id=user.uid,
            action="mostrador.create",
            entity_type="venta_mostrador",
            entity_id=venta.id,
            payload={
                "pedido_id": pedido.id,
                "total": str(pedido.total),
                "atajo": "mostrador_authorized",
                "permiso_transicion": "orders:dispatch",
            },
        )
        self._db.commit()
        self._db.refresh(venta)
        return VentaMostradorReadSchema.model_validate(venta)

