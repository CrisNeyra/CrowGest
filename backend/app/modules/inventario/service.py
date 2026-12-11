"""Logica de negocio del modulo inventario."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import bad_request, forbidden, not_found
from app.core.rbac import has_permission
from app.modules.inventario.models import StockMovement
from app.modules.inventario.repository import InventarioRepository
from app.modules.inventario.schemas import (
    AjusteStockResultSchema,
    AjusteStockSchema,
    StockMovementReadSchema,
)
from app.modules.maestros.repository import MaestrosRepository
from app.modules.ventas.repository import VentasRepository


class InventarioService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = InventarioRepository(db)
        self._maestros = MaestrosRepository(db)
        self._ventas_repo = VentasRepository(db)

    def _movement_to_read(self, movement: StockMovement) -> StockMovementReadSchema:
        return StockMovementReadSchema(
            id=str(movement.id),
            tipo=movement.tipo,
            producto_id=movement.producto_id,
            producto_nombre=movement.producto_nombre,
            cantidad=movement.cantidad,
            stock_anterior=movement.stock_anterior,
            stock_nuevo=movement.stock_nuevo,
            referencia_tipo=movement.referencia_tipo,
            referencia_id=movement.referencia_id,
            motivo=movement.motivo,
            user_id=movement.user_id,
            created_at=movement.created_at,
        )

    def list_movimientos(
        self,
        *,
        producto_id: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
    ) -> list[StockMovementReadSchema]:
        rows = self._repo.list_movements(
            producto_id=producto_id,
            desde=desde,
            hasta=hasta,
        )
        return [self._movement_to_read(r) for r in rows]

    def apply_stock_delta(
        self,
        *,
        producto_id: str,
        cantidad: Decimal,
        tipo: str,
        user_id: str,
        referencia_tipo: str | None = None,
        referencia_id: str | None = None,
        motivo: str | None = None,
        allow_negative: bool = False,
        commit: bool = True,
    ) -> StockMovement:
        product = self._maestros.get_product(producto_id, for_update=True)
        if product is None:
            raise not_found("Producto no encontrado", "PRODUCT_NOT_FOUND")

        delta = Decimal(str(cantidad)).quantize(Decimal("0.0001"))
        if delta == 0:
            raise bad_request("La cantidad debe ser distinta de cero", "ZERO_QUANTITY")

        stock_anterior = Decimal(str(product.stock or 0))
        stock_nuevo = stock_anterior + delta

        if stock_nuevo < 0 and not allow_negative:
            raise bad_request(
                f"Stock insuficiente para {product.nombre} (disponible: {stock_anterior})",
                "INSUFFICIENT_STOCK",
            )

        if stock_nuevo < 0:
            stock_nuevo = Decimal("0")
        product.stock = stock_nuevo

        movement = StockMovement(
            id=uuid.uuid4(),
            tipo=tipo,
            producto_id=producto_id,
            producto_nombre=product.nombre,
            cantidad=Decimal(str(delta)),
            stock_anterior=stock_anterior,
            stock_nuevo=stock_nuevo,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
            motivo=motivo,
            user_id=user_id,
        )
        self._repo.add_movement(movement)

        if commit:
            self._db.commit()
            self._db.refresh(movement)

        return movement

    def apply_items_stock_delta(
        self,
        *,
        items: list[dict[str, object]],
        signo: int,
        tipo: str,
        user_id: str,
        referencia_tipo: str | None = None,
        referencia_id: str | None = None,
        motivo: str | None = None,
        commit: bool = True,
    ) -> list[StockMovement]:
        movements: list[StockMovement] = []
        for item in items:
            producto_id = str(item.get("producto_id") or item.get("productoId") or "")
            if not producto_id:
                continue
            cantidad_raw = item.get("cantidad", 0)
            cantidad = Decimal(str(cantidad_raw)) * signo
            mov = self.apply_stock_delta(
                producto_id=producto_id,
                cantidad=cantidad,
                tipo=tipo,
                user_id=user_id,
                referencia_tipo=referencia_tipo,
                referencia_id=referencia_id,
                motivo=motivo,
                commit=False,
            )
            movements.append(mov)

        if commit:
            self._db.commit()
            for mov in movements:
                self._db.refresh(mov)

        return movements

    def ajustar_stock_manual(
        self, data: AjusteStockSchema, user: CurrentUser
    ) -> AjusteStockResultSchema:
        if not has_permission(user.permissions, "stock:adjust"):
            raise forbidden("Sin permiso stock:adjust", "FORBIDDEN")
        movement = self.apply_stock_delta(
            producto_id=data.producto_id,
            cantidad=data.cantidad,
            tipo="ajuste_manual",
            user_id=user.uid,
            referencia_tipo="ajuste",
            referencia_id=data.producto_id,
            motivo=data.motivo,
        )
        self._ventas_repo.add_audit(
            user_id=user.uid,
            action="stock.ajuste_manual",
            entity_type="producto",
            entity_id=data.producto_id,
            payload={"cantidad": str(data.cantidad), "motivo": data.motivo},
            motivo=data.motivo,
        )
        self._db.commit()
        self._db.refresh(movement)
        read = self._movement_to_read(movement)
        return AjusteStockResultSchema(
            movimiento=read,
            stock_anterior=movement.stock_anterior,
            stock_nuevo=movement.stock_nuevo,
        )

    def revertir_remito_stock(
        self,
        *,
        items: list[dict[str, object]],
        remito_id: str,
        user_id: str,
        motivo: str | None = None,
        commit: bool = True,
    ) -> list[StockMovement]:
        return self.apply_items_stock_delta(
            items=items,
            signo=1,
            tipo="reversa_remito",
            user_id=user_id,
            referencia_tipo="remito",
            referencia_id=remito_id,
            motivo=motivo or "Reversa por desvinculacion de comprobante",
            commit=commit,
        )
