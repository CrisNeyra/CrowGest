"""Comisiones por vendedor: agregados y totales en SQL, página en el servidor."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import String, case, cast, exists, func, select, text
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement

from app.core.exceptions import bad_request
from app.modules.comisiones.schemas import (
    ComisionDetallePaginaSchema,
    ComisionPaginaSchema,
    ComisionTotalesSchema,
)
from app.modules.maestros.models import Vendedor
from app.modules.reportes.schemas import ComisionDetalleSchema, ComisionModo, ComisionVendedorSchema
from app.modules.tesoreria.models import MovimientoTesoreria, Pago
from app.modules.ventas.models import Comprobante
from app.modules.ventas.operaciones_models import Pedido

ZERO = Decimal("0")
HUNDRED = Decimal("100")
MODOS: frozenset[str] = frozenset(
    {"facturado", "cobrado", "acreditado", "sin_acreditar", "producto"}
)


def _q(value: object) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.0001"))


def _pct(base: Decimal, porcentaje: Decimal) -> Decimal:
    return (base * porcentaje / HUNDRED).quantize(Decimal("0.0001"))


def _vendedor_sql(dialect: str) -> ColumnElement[Any]:
    if dialect == "postgresql":
        expr: ColumnElement[Any] = func.coalesce(
            func.nullif(Pedido.metadata_.op("->>")("vendedorId"), ""),
            func.nullif(Pedido.metadata_.op("->>")("vendedor_id"), ""),
        )
        return expr
    extraido: ColumnElement[Any] = func.coalesce(
        func.nullif(func.json_extract(Pedido.metadata_, "$.vendedorId"), ""),
        func.nullif(func.json_extract(Pedido.metadata_, "$.vendedor_id"), ""),
    )
    return extraido


def _rango(column: Any, fecha_desde: date | None, fecha_hasta: date | None) -> list[Any]:
    filtros: list[Any] = []
    if fecha_desde is not None:
        filtros.append(func.date(column) >= fecha_desde.isoformat())
    if fecha_hasta is not None:
        filtros.append(func.date(column) <= fecha_hasta.isoformat())
    return filtros


class ComisionesService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def _dialect(self) -> str:
        return self._db.get_bind().dialect.name

    def pagina(
        self,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        vendedor_id: str | None = None,
        modo: ComisionModo = "facturado",
        page: int = 1,
        page_size: int = 20,
    ) -> ComisionPaginaSchema:
        if modo not in MODOS:
            raise bad_request("Modo de comision invalido", "COMISION_MODO")
        filas = self._filas(fecha_desde, fecha_hasta, vendedor_id)
        filas.sort(key=lambda row: _base(row, modo) * row["comision_porcentaje"], reverse=True)
        total = len(filas)
        inicio = (page - 1) * page_size
        pagina = filas[inicio : inicio + page_size]
        totales = _totales(filas, modo)
        return ComisionPaginaSchema(
            items=[_schema(row, modo) for row in pagina],
            page=page,
            page_size=page_size,
            total=total,
            totales=totales,
        )

    def detalle(
        self,
        *,
        vendedor_id: str,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        modo: ComisionModo = "facturado",
        page: int = 1,
        page_size: int = 50,
    ) -> ComisionDetallePaginaSchema:
        if modo not in MODOS:
            raise bad_request("Modo de comision invalido", "COMISION_MODO")
        pct = self._porcentaje(vendedor_id)
        filas = self._detalle_filas(vendedor_id, fecha_desde, fecha_hasta, modo, pct)
        total_comision = _q(sum((fila.comision for fila in filas), ZERO))
        inicio = (page - 1) * page_size
        return ComisionDetallePaginaSchema(
            items=filas[inicio : inicio + page_size],
            page=page,
            page_size=page_size,
            total=len(filas),
            comision=total_comision,
        )

    def _porcentaje(self, vendedor_id: str) -> Decimal:
        pct = self._db.scalar(
            select(Vendedor.comision_porcentaje).where(Vendedor.id == vendedor_id)
        )
        return _q(pct)

    def _filas(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        vendedor_id: str | None,
    ) -> list[dict[str, Any]]:
        facturado = self._facturado(fecha_desde, fecha_hasta, vendedor_id)
        cobrado = self._cobrado(fecha_desde, fecha_hasta, vendedor_id)
        productos = self._productos(fecha_desde, fecha_hasta, vendedor_id)
        ids = set(facturado) | set(cobrado) | set(productos)
        if not ids:
            return []
        vendedores = {
            row.id: row
            for row in self._db.scalars(select(Vendedor).where(Vendedor.id.in_(ids))).all()
        }
        filas: list[dict[str, Any]] = []
        for vid in ids:
            vendedor = vendedores.get(vid)
            fac = facturado.get(vid, {})
            cob = cobrado.get(vid, {})
            filas.append(
                {
                    "vendedor_id": vid,
                    "vendedor": vendedor.nombre if vendedor is not None else "Vendedor",
                    "comision_porcentaje": _q(
                        vendedor.comision_porcentaje if vendedor is not None else ZERO
                    ),
                    "operaciones": int(fac.get("operaciones", 0)),
                    "base_facturada": _q(fac.get("base_facturada", ZERO)),
                    "base_cobrada": _q(cob.get("base_cobrada", ZERO)),
                    "base_acreditada": _q(cob.get("base_acreditada", ZERO)),
                    "base_sin_acreditar": _q(cob.get("base_sin_acreditar", ZERO)),
                    "base_productos": _q(productos.get(vid, ZERO)),
                }
            )
        return filas

    def _vid(self) -> ColumnElement[Any]:
        return _vendedor_sql(self._dialect())

    def _facturado(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        vendedor_id: str | None,
    ) -> dict[str, dict[str, Decimal | int]]:
        vid = self._vid()
        fecha = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        stmt = (
            select(
                vid.label("vendedor_id"),
                func.count(Comprobante.id).label("operaciones"),
                func.coalesce(func.sum(Comprobante.total), 0).label("base_facturada"),
            )
            .select_from(Comprobante)
            .join(Pedido, Pedido.id == Comprobante.pedido_id)
            .where(
                Comprobante.es_nota_credito.is_(False),
                Comprobante.estado_fiscal != "anulado",
                vid.is_not(None),
                vid != "",
                *_rango(fecha, fecha_desde, fecha_hasta),
            )
            .group_by(vid)
        )
        if vendedor_id:
            stmt = stmt.where(vid == vendedor_id)
        rows = self._db.execute(stmt).all()
        return {
            str(row.vendedor_id): {
                "operaciones": int(row.operaciones or 0),
                "base_facturada": _q(row.base_facturada),
            }
            for row in rows
            if row.vendedor_id
        }

    def _cobrado(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        vendedor_id: str | None,
    ) -> dict[str, dict[str, Decimal]]:
        vid = self._vid()
        fecha_comp = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        acreditado = exists(
            select(MovimientoTesoreria.id).where(
                MovimientoTesoreria.referencia == Pago.id,
                MovimientoTesoreria.conciliado.is_(True),
                MovimientoTesoreria.anulado.is_(False),
            )
        )
        acred = func.coalesce(
            func.sum(case((acreditado, Pago.monto), else_=0)),
            0,
        )
        cobrado = func.coalesce(func.sum(Pago.monto), 0)
        stmt = (
            select(
                vid.label("vendedor_id"),
                cobrado.label("base_cobrada"),
                acred.label("base_acreditada"),
            )
            .select_from(Pago)
            .join(
                Comprobante,
                func.replace(cast(Comprobante.id, String), "-", "")
                == func.replace(Pago.comprobante_id, "-", ""),
            )
            .join(Pedido, Pedido.id == Comprobante.pedido_id)
            .where(
                Pago.cliente_id.is_not(None),
                Pago.estado != "anulado",
                Comprobante.es_nota_credito.is_(False),
                Comprobante.estado_fiscal != "anulado",
                vid.is_not(None),
                vid != "",
                *_rango(fecha_comp, fecha_desde, fecha_hasta),
                *_rango(Pago.created_at, fecha_desde, fecha_hasta),
            )
            .group_by(vid)
        )
        if vendedor_id:
            stmt = stmt.where(vid == vendedor_id)
        rows = self._db.execute(stmt).all()
        result: dict[str, dict[str, Decimal]] = {}
        for row in rows:
            if not row.vendedor_id:
                continue
            cob = _q(row.base_cobrada)
            acr = _q(row.base_acreditada)
            result[str(row.vendedor_id)] = {
                "base_cobrada": cob,
                "base_acreditada": acr,
                "base_sin_acreditar": _q(cob - acr),
            }
        return result

    def _productos(
        self,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        vendedor_id: str | None,
    ) -> dict[str, Decimal]:
        dialect = self._dialect()
        if dialect == "postgresql":
            vid = (
                "COALESCE(NULLIF(p.metadata->>'vendedorId', ''),"
                " NULLIF(p.metadata->>'vendedor_id', ''))"
            )
            item_sum = "COALESCE(SUM((elem->>'subtotal')::numeric), 0)"
            lateral = (
                "CROSS JOIN LATERAL jsonb_array_elements("
                "CASE WHEN jsonb_typeof(c.items) = 'array' THEN c.items "
                "ELSE '[]'::jsonb END) elem"
            )
        else:
            vid = (
                "COALESCE(NULLIF(json_extract(p.metadata, '$.vendedorId'), ''),"
                " NULLIF(json_extract(p.metadata, '$.vendedor_id'), ''))"
            )
            item_sum = "COALESCE(SUM(CAST(json_extract(j.value, '$.subtotal') AS NUMERIC)), 0)"
            lateral = "JOIN json_each(c.items) AS j"
        sql = f"""
            SELECT {vid} AS vendedor_id, {item_sum} AS base
            FROM comprobantes c
            JOIN pedidos p ON p.id = c.pedido_id
            {lateral}
            WHERE c.es_nota_credito = :nc
              AND c.estado_fiscal != 'anulado'
              AND {vid} IS NOT NULL
              AND {vid} != ''
              AND (:desde IS NULL OR date(COALESCE(c.fecha_emision_fiscal, c.created_at)) >= :desde)
              AND (:hasta IS NULL OR date(COALESCE(c.fecha_emision_fiscal, c.created_at)) <= :hasta)
              AND (:vendedor IS NULL OR {vid} = :vendedor)
            GROUP BY 1
        """
        rows = self._db.execute(
            text(sql),
            {
                "nc": False,
                "desde": None if fecha_desde is None else fecha_desde.isoformat(),
                "hasta": None if fecha_hasta is None else fecha_hasta.isoformat(),
                "vendedor": vendedor_id,
            },
        ).all()
        return {str(row.vendedor_id): _q(row.base) for row in rows if row.vendedor_id}

    def _detalle_filas(
        self,
        vendedor_id: str,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        modo: ComisionModo,
        pct: Decimal,
    ) -> list[ComisionDetalleSchema]:
        if modo in {"cobrado", "acreditado", "sin_acreditar"}:
            return self._detalle_pagos(vendedor_id, fecha_desde, fecha_hasta, modo, pct)
        if modo == "producto":
            return self._detalle_productos(vendedor_id, fecha_desde, fecha_hasta, pct)
        return self._detalle_facturado(vendedor_id, fecha_desde, fecha_hasta, pct)

    def _detalle_facturado(
        self,
        vendedor_id: str,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        pct: Decimal,
    ) -> list[ComisionDetalleSchema]:
        vid = self._vid()
        fecha = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        stmt = (
            select(Comprobante)
            .join(Pedido, Pedido.id == Comprobante.pedido_id)
            .where(
                vid == vendedor_id,
                Comprobante.es_nota_credito.is_(False),
                Comprobante.estado_fiscal != "anulado",
                *_rango(fecha, fecha_desde, fecha_hasta),
            )
            .order_by(fecha.desc())
        )
        items: list[ComisionDetalleSchema] = []
        for comp in self._db.scalars(stmt).all():
            base = _q(comp.total)
            items.append(
                ComisionDetalleSchema(
                    id=str(comp.id),
                    fecha=comp.fecha_emision_fiscal or comp.created_at,
                    comprobante=comp.numero_fiscal or comp.numero_interno,
                    tipo="Facturación",
                    base=base,
                    comision=_pct(base, pct),
                )
            )
        return items

    def _detalle_pagos(
        self,
        vendedor_id: str,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        modo: ComisionModo,
        pct: Decimal,
    ) -> list[ComisionDetalleSchema]:
        vid = self._vid()
        fecha_comp = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        acreditado = exists(
            select(MovimientoTesoreria.id).where(
                MovimientoTesoreria.referencia == Pago.id,
                MovimientoTesoreria.conciliado.is_(True),
                MovimientoTesoreria.anulado.is_(False),
            )
        )
        stmt = (
            select(Pago, Comprobante.numero_interno, acreditado.label("acreditado"))
            .join(
                Comprobante,
                func.replace(cast(Comprobante.id, String), "-", "")
                == func.replace(Pago.comprobante_id, "-", ""),
            )
            .join(Pedido, Pedido.id == Comprobante.pedido_id)
            .where(
                vid == vendedor_id,
                Pago.cliente_id.is_not(None),
                Pago.estado != "anulado",
                Comprobante.es_nota_credito.is_(False),
                Comprobante.estado_fiscal != "anulado",
                *_rango(fecha_comp, fecha_desde, fecha_hasta),
                *_rango(Pago.created_at, fecha_desde, fecha_hasta),
            )
            .order_by(Pago.created_at.desc())
        )
        if modo == "acreditado":
            stmt = stmt.where(acreditado)
        elif modo == "sin_acreditar":
            stmt = stmt.where(~acreditado)
        items: list[ComisionDetalleSchema] = []
        for pago, numero, esta_acreditado in self._db.execute(stmt).all():
            base = _q(pago.monto)
            items.append(
                ComisionDetalleSchema(
                    id=pago.id,
                    fecha=pago.created_at,
                    comprobante=numero,
                    tipo="Cobranza acreditada" if esta_acreditado else "Cobranza sin acreditar",
                    base=base,
                    comision=_pct(base, pct),
                )
            )
        return items

    def _detalle_productos(
        self,
        vendedor_id: str,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        pct: Decimal,
    ) -> list[ComisionDetalleSchema]:
        vid = self._vid()
        fecha = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        stmt = (
            select(Comprobante)
            .join(Pedido, Pedido.id == Comprobante.pedido_id)
            .where(
                vid == vendedor_id,
                Comprobante.es_nota_credito.is_(False),
                Comprobante.estado_fiscal != "anulado",
                *_rango(fecha, fecha_desde, fecha_hasta),
            )
            .order_by(fecha.desc())
        )
        items: list[ComisionDetalleSchema] = []
        for comp in self._db.scalars(stmt).all():
            for idx, raw in enumerate(comp.items or []):
                base = _q(raw.get("subtotal") or ZERO)
                nombre = str(raw.get("nombre") or raw.get("producto_id") or "Item")
                items.append(
                    ComisionDetalleSchema(
                        id=f"{comp.id}-{idx}",
                        fecha=comp.fecha_emision_fiscal or comp.created_at,
                        comprobante=nombre,
                        tipo=f"Producto · {comp.numero_interno}",
                        base=base,
                        comision=_pct(base, pct),
                    )
                )
        return items


def _base(row: dict[str, Any], modo: ComisionModo) -> Decimal:
    if modo == "cobrado":
        return _q(row["base_cobrada"])
    if modo == "acreditado":
        return _q(row["base_acreditada"])
    if modo == "sin_acreditar":
        return _q(row["base_sin_acreditar"])
    if modo == "producto":
        return _q(row["base_productos"])
    return _q(row["base_facturada"])


def _schema(row: dict[str, Any], modo: ComisionModo) -> ComisionVendedorSchema:
    base = _base(row, modo)
    return ComisionVendedorSchema(
        vendedor_id=row["vendedor_id"],
        vendedor=row["vendedor"],
        comision_porcentaje=row["comision_porcentaje"],
        operaciones=row["operaciones"],
        base_facturada=row["base_facturada"],
        base_cobrada=row["base_cobrada"],
        base_acreditada=row["base_acreditada"],
        base_sin_acreditar=row["base_sin_acreditar"],
        base_productos=row["base_productos"],
        base_calculo=base,
        comision=_pct(base, row["comision_porcentaje"]),
    )


def _totales(filas: list[dict[str, Any]], modo: ComisionModo) -> ComisionTotalesSchema:
    base = _q(sum((_base(row, modo) for row in filas), ZERO))
    comision = _q(sum((_pct(_base(row, modo), row["comision_porcentaje"]) for row in filas), ZERO))
    return ComisionTotalesSchema(
        operaciones=sum(int(row["operaciones"]) for row in filas),
        base_facturada=_q(sum((row["base_facturada"] for row in filas), ZERO)),
        base_cobrada=_q(sum((row["base_cobrada"] for row in filas), ZERO)),
        base_acreditada=_q(sum((row["base_acreditada"] for row in filas), ZERO)),
        base_sin_acreditar=_q(sum((row["base_sin_acreditar"] for row in filas), ZERO)),
        base_productos=_q(sum((row["base_productos"] for row in filas), ZERO)),
        base_calculo=base,
        comision=comision,
    )
