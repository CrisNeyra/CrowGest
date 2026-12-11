"""Acceso a datos del modulo ventas."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.sequence_model import next_document_numero
from app.modules.ventas.models import (
    AuditLog,
    Comprobante,
    EstadoFiscal,
    Remito,
    RemitoComprobanteVinculo,
)


class VentasRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add_audit(
        self,
        *,
        user_id: str,
        action: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, object] | None = None,
        motivo: str | None = None,
    ) -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
            motivo=motivo,
        )
        self._db.add(log)
        return log

    def count_comprobantes_fiscales_pv(self, punto_venta: int) -> int:
        stmt = select(func.count()).select_from(Comprobante).where(
            Comprobante.punto_venta == punto_venta,
            Comprobante.cae.isnot(None),
        )
        return int(self._db.scalar(stmt) or 0)

    def get_comprobante(self, comprobante_id: uuid.UUID) -> Comprobante | None:
        return self._db.get(Comprobante, comprobante_id)

    def get_remito(self, remito_id: uuid.UUID) -> Remito | None:
        return self._db.get(Remito, remito_id)

    def list_comprobantes(self, limit: int = 100) -> list[Comprobante]:
        cap = max(1, min(limit, 200))
        stmt = (
            select(Comprobante)
            .options(selectinload(Comprobante.vinculos_remito))
            .order_by(Comprobante.created_at.desc())
            .limit(cap)
        )
        return list(self._db.scalars(stmt).unique().all())

    def vinculos_activos_por_remito(self, remito_id: uuid.UUID) -> list[RemitoComprobanteVinculo]:
        stmt = select(RemitoComprobanteVinculo).where(
            RemitoComprobanteVinculo.remito_id == remito_id,
            RemitoComprobanteVinculo.activo.is_(True),
        )
        return list(self._db.scalars(stmt).all())

    def vinculo_activo(
        self, remito_id: uuid.UUID, comprobante_id: uuid.UUID
    ) -> RemitoComprobanteVinculo | None:
        stmt = select(RemitoComprobanteVinculo).where(
            RemitoComprobanteVinculo.remito_id == remito_id,
            RemitoComprobanteVinculo.comprobante_id == comprobante_id,
            RemitoComprobanteVinculo.activo.is_(True),
        )
        return self._db.scalar(stmt)

    def create_comprobante(
        self,
        *,
        numero_interno: str,
        cliente_id: str,
        items: list[dict[str, object]],
        total: Decimal,
        pedido_id: str | None = None,
        pedido_numero: str | None = None,
        observaciones: str | None = None,
    ) -> Comprobante:
        comp = Comprobante(
            numero_interno=numero_interno,
            cliente_id=cliente_id,
            pedido_id=pedido_id,
            pedido_numero=pedido_numero,
            items=items,
            total=total,
            saldo_pendiente=total,
            observaciones=observaciones,
            estado_fiscal=EstadoFiscal.BORRADOR.value,
        )
        self._db.add(comp)
        self._db.flush()
        return comp

    def crear_vinculo(
        self, remito_id: uuid.UUID, comprobante_id: uuid.UUID
    ) -> RemitoComprobanteVinculo:
        vinculo = RemitoComprobanteVinculo(
            remito_id=remito_id,
            comprobante_id=comprobante_id,
            activo=True,
        )
        self._db.add(vinculo)
        self._db.flush()
        return vinculo

    def desactivar_vinculo(self, vinculo: RemitoComprobanteVinculo) -> None:
        vinculo.activo = False

    def next_numero_interno(self) -> str:
        return next_document_numero(self._db, "F", "F", column=Comprobante.numero_interno)

    def next_numero_fiscal(self, punto_venta: int, tipo_comprobante: str, letra: str) -> int:
        stmt = select(func.max(Comprobante.numero_fiscal)).where(
            Comprobante.punto_venta == punto_venta,
            Comprobante.tipo_comprobante == tipo_comprobante,
            Comprobante.letra == letra,
            Comprobante.numero_fiscal.is_not(None),
        )
        if self._db.get_bind().dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        raw = self._db.scalar(stmt)
        if raw is None:
            return 1
        try:
            return int(str(raw).lstrip("0") or "0") + 1
        except ValueError:
            return 1
