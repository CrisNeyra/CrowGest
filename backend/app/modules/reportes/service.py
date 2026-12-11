"""Agregados de reportes, comisiones y exportacion."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.modules.comisiones.service import ComisionesService
from app.modules.maestros.models import Customer, Product, Supplier, Vendedor
from app.modules.reportes.export_files import Cell, build_csv, build_pdf, build_xlsx
from app.modules.reportes.schemas import (
    ComisionDetalleSchema,
    ComisionModo,
    ComisionVendedorSchema,
    ExportFormato,
    ResumenMaestrosSchema,
    ResumenVentasSchema,
    TablaReporteSchema,
)
from app.modules.ventas.models import Comprobante, EstadoFiscal
from app.modules.ventas.operaciones_models import Pedido

ZERO = Decimal("0")
HUNDRED = Decimal("100")
MODOS: frozenset[str] = frozenset(
    {"facturado", "cobrado", "acreditado", "sin_acreditar", "producto"}
)
TABLAS_SOPORTADAS: frozenset[str] = frozenset(
    {
        "ventas_cliente",
        "ventas_producto",
        "ventas_vendedor",
        "pedidos_estado",
        "facturacion_deuda",
        "ranking_clientes",
        "deuda_clientes",
        "comisiones",
    }
)


def _bound_start(value: date | None) -> datetime | None:
    if value is None:
        return None
    return datetime.combine(value, time.min, tzinfo=UTC)


def _bound_end(value: date | None) -> datetime | None:
    if value is None:
        return None
    return datetime.combine(value, time.max, tzinfo=UTC)


def _apply_range(
    stmt: Any,
    column: Any,
    fecha_desde: date | None,
    fecha_hasta: date | None,
) -> Any:
    start = _bound_start(fecha_desde)
    end = _bound_end(fecha_hasta)
    if start is not None:
        stmt = stmt.where(column >= start)
    if end is not None:
        stmt = stmt.where(column <= end)
    return stmt


def _dec(value: object) -> Decimal:
    return Decimal(str(value or 0))


def _pct(base: Decimal, porcentaje: Decimal) -> Decimal:
    return (base * porcentaje / HUNDRED).quantize(Decimal("0.0001"))


def _comp_fecha(comp: Comprobante) -> datetime:
    return comp.fecha_emision_fiscal or comp.created_at


def _in_range(value: datetime | None, fecha_desde: date | None, fecha_hasta: date | None) -> bool:
    if value is None:
        return False
    start = _bound_start(fecha_desde)
    end = _bound_end(fecha_hasta)
    aware = value if value.tzinfo else value.replace(tzinfo=UTC)
    if start is not None and aware < start:
        return False
    return not (end is not None and aware > end)


def _filter_search(rows: list[dict[str, Any]], busqueda: str) -> list[dict[str, Any]]:
    term = busqueda.strip().lower()
    if not term:
        return rows
    found: list[dict[str, Any]] = []
    for row in rows:
        blob = " ".join(str(value).lower() for key, value in row.items() if key != "id")
        if term in blob:
            found.append(row)
    return found


def _cell_value(value: object) -> Cell:
    if value is None or isinstance(value, str | int | Decimal):
        return value
    return str(value)


def _vendor_id_from_pedido(pedido: Pedido | None) -> str | None:
    if pedido is None or not pedido.metadata_:
        return None
    meta = pedido.metadata_
    raw = meta.get("vendedorId") or meta.get("vendedor_id")
    if raw is None or str(raw).strip() == "":
        return None
    return str(raw)


class ReportesService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def resumen_ventas(
        self, fecha_desde: date | None = None, fecha_hasta: date | None = None
    ) -> ResumenVentasSchema:
        stmt_comp = select(func.count()).select_from(Comprobante)
        stmt_fact = select(func.coalesce(func.sum(Comprobante.total), 0))
        stmt_comp = _apply_range(stmt_comp, Comprobante.created_at, fecha_desde, fecha_hasta)
        stmt_fact = _apply_range(stmt_fact, Comprobante.created_at, fecha_desde, fecha_hasta)

        stmt_pend = select(func.count()).select_from(Pedido).where(Pedido.estado == "pending")
        stmt_auth = select(func.count()).select_from(Pedido).where(Pedido.estado == "authorized")
        stmt_pend = _apply_range(stmt_pend, Pedido.created_at, fecha_desde, fecha_hasta)
        stmt_auth = _apply_range(stmt_auth, Pedido.created_at, fecha_desde, fecha_hasta)

        total_comp = self._db.scalar(stmt_comp) or 0
        total_fact = self._db.scalar(stmt_fact) or Decimal("0")
        return ResumenVentasSchema(
            total_comprobantes=int(total_comp),
            total_facturado=Decimal(str(total_fact)),
            pedidos_pendientes=int(self._db.scalar(stmt_pend) or 0),
            pedidos_autorizados=int(self._db.scalar(stmt_auth) or 0),
        )

    def resumen_maestros(self) -> ResumenMaestrosSchema:
        return ResumenMaestrosSchema(
            clientes=int(self._db.scalar(select(func.count()).select_from(Customer)) or 0),
            productos=int(self._db.scalar(select(func.count()).select_from(Product)) or 0),
            proveedores=int(self._db.scalar(select(func.count()).select_from(Supplier)) or 0),
        )

    def _vendedores_map(self) -> dict[str, Vendedor]:
        return {v.id: v for v in self._db.scalars(select(Vendedor)).all()}

    def _pedidos_map(self, ids: set[str]) -> dict[str, Pedido]:
        if not ids:
            return {}
        rows = self._db.scalars(select(Pedido).where(Pedido.id.in_(ids))).all()
        return {p.id: p for p in rows}

    def _comprobantes_comisionables(
        self, fecha_desde: date | None, fecha_hasta: date | None
    ) -> list[Comprobante]:
        stmt = select(Comprobante).where(
            Comprobante.es_nota_credito.is_(False),
            Comprobante.estado_fiscal != EstadoFiscal.ANULADO.value,
        )
        fecha = func.coalesce(Comprobante.fecha_emision_fiscal, Comprobante.created_at)
        stmt = _apply_range(stmt, fecha, fecha_desde, fecha_hasta)
        return list(self._db.scalars(stmt).all())

    def listar_comisiones(
        self,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        vendedor_id: str | None = None,
        modo: ComisionModo = "facturado",
        limit: int = 100,
    ) -> list[ComisionVendedorSchema]:
        pagina = ComisionesService(self._db).pagina(
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            vendedor_id=vendedor_id,
            modo=modo,
            page=1,
            page_size=max(1, min(limit, 200)),
        )
        return pagina.items

    def detalle_comisiones(
        self,
        *,
        vendedor_id: str,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        modo: ComisionModo = "facturado",
    ) -> list[ComisionDetalleSchema]:
        pagina = ComisionesService(self._db).detalle(
            vendedor_id=vendedor_id,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            modo=modo,
            page=1,
            page_size=200,
        )
        return pagina.items

    def tabla_reporte(
        self,
        tipo: str,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        cliente_id: str | None = None,
        producto_id: str | None = None,
        vendedor_id: str | None = None,
        modo: ComisionModo = "facturado",
        busqueda: str = "",
    ) -> TablaReporteSchema:
        if tipo not in TABLAS_SOPORTADAS:
            raise bad_request("Tipo de reporte no soportado", "REPORTE_TIPO")
        if tipo == "comisiones":
            rows_c = self.listar_comisiones(
                fecha_desde=fecha_desde,
                fecha_hasta=fecha_hasta,
                vendedor_id=vendedor_id,
                modo=modo,
            )
            mapped = [
                {
                    "id": r.vendedor_id,
                    "Vendedor": r.vendedor,
                    "%": r.comision_porcentaje,
                    "Operaciones": r.operaciones,
                    "Facturado": r.base_facturada,
                    "Cobrado": r.base_cobrada,
                    "Acreditado": r.base_acreditada,
                    "Base cálculo": r.base_calculo,
                    "Comisión": r.comision,
                }
                for r in rows_c
            ]
            return TablaReporteSchema(
                tipo=tipo,
                columns=[
                    "Vendedor",
                    "%",
                    "Operaciones",
                    "Facturado",
                    "Cobrado",
                    "Acreditado",
                    "Base cálculo",
                    "Comisión",
                ],
                rows=_filter_search(mapped, busqueda),
            )
        return self._tabla_ventas(
            tipo,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            cliente_id=cliente_id,
            producto_id=producto_id,
            vendedor_id=vendedor_id,
            busqueda=busqueda,
        )

    def _tabla_ventas(
        self,
        tipo: str,
        *,
        fecha_desde: date | None,
        fecha_hasta: date | None,
        cliente_id: str | None,
        producto_id: str | None,
        vendedor_id: str | None,
        busqueda: str,
    ) -> TablaReporteSchema:
        clientes = {c.id: c.nombre for c in self._db.scalars(select(Customer)).all()}
        comps = self._comprobantes_comisionables(fecha_desde, fecha_hasta)
        if cliente_id:
            comps = [c for c in comps if c.cliente_id == cliente_id]
        pedidos = self._pedidos_map({c.pedido_id for c in comps if c.pedido_id})

        if tipo in {"ventas_cliente", "ranking_clientes"}:
            grouped: dict[str, dict[str, Any]] = {}
            for comp in comps:
                row = grouped.setdefault(
                    comp.cliente_id,
                    {
                        "id": comp.cliente_id,
                        "Cliente": clientes.get(comp.cliente_id, "Cliente"),
                        "Operaciones": 0,
                        "Total": ZERO,
                    },
                )
                row["Operaciones"] += 1
                row["Total"] += _dec(comp.total)
            rows = sorted(grouped.values(), key=lambda r: r["Total"], reverse=True)
            return TablaReporteSchema(
                tipo=tipo,
                columns=["Cliente", "Operaciones", "Total"],
                rows=_filter_search(rows, busqueda),
            )

        if tipo == "ventas_producto":
            grouped_p: dict[str, dict[str, Any]] = {}
            for comp in comps:
                for raw in comp.items or []:
                    pid = str(raw.get("producto_id") or "")
                    if producto_id and pid != producto_id:
                        continue
                    nombre = str(raw.get("nombre") or pid or "Producto")
                    row = grouped_p.setdefault(
                        pid or nombre,
                        {"id": pid or nombre, "Producto": nombre, "Unidades": ZERO, "Total": ZERO},
                    )
                    row["Unidades"] += _dec(raw.get("cantidad") or ZERO)
                    row["Total"] += _dec(raw.get("subtotal") or ZERO)
            rows_p = sorted(grouped_p.values(), key=lambda r: r["Total"], reverse=True)
            return TablaReporteSchema(
                tipo=tipo,
                columns=["Producto", "Unidades", "Total"],
                rows=_filter_search(rows_p, busqueda),
            )

        if tipo == "ventas_vendedor":
            vendedores = self._vendedores_map()
            grouped_v: dict[str, dict[str, Any]] = {}
            for comp in comps:
                pedido = pedidos.get(comp.pedido_id) if comp.pedido_id else None
                vid = _vendor_id_from_pedido(pedido) or "sin-vendedor"
                if vendedor_id and vid != vendedor_id:
                    continue
                nombre = vendedores[vid].nombre if vid in vendedores else "Sin vendedor"
                row = grouped_v.setdefault(
                    vid,
                    {
                        "id": vid,
                        "Vendedor": nombre,
                        "Comprobantes": 0,
                        "Facturado": ZERO,
                        "Cobrado": ZERO,
                        "Deuda": ZERO,
                    },
                )
                total = _dec(comp.total)
                pendiente = _dec(comp.saldo_pendiente)
                row["Comprobantes"] += 1
                row["Facturado"] += total
                row["Cobrado"] += max(ZERO, total - pendiente)
                row["Deuda"] += pendiente
            rows_v = sorted(grouped_v.values(), key=lambda r: r["Facturado"], reverse=True)
            return TablaReporteSchema(
                tipo=tipo,
                columns=["Vendedor", "Comprobantes", "Facturado", "Cobrado", "Deuda"],
                rows=_filter_search(rows_v, busqueda),
            )

        if tipo == "pedidos_estado":
            stmt = select(Pedido)
            stmt = _apply_range(stmt, Pedido.created_at, fecha_desde, fecha_hasta)
            pedidos_all = list(self._db.scalars(stmt.limit(2000)).all())
            counts: dict[str, int] = defaultdict(int)
            montos: dict[str, Decimal] = defaultdict(lambda: ZERO)
            for pedido in pedidos_all:
                counts[pedido.estado] += 1
                montos[pedido.estado] += _dec(pedido.total)
            rows_e = [
                {
                    "id": estado,
                    "Estado": estado,
                    "Cantidad": counts[estado],
                    "Total": montos[estado],
                }
                for estado in sorted(counts)
            ]
            return TablaReporteSchema(
                tipo=tipo,
                columns=["Estado", "Cantidad", "Total"],
                rows=_filter_search(rows_e, busqueda),
            )

        grouped_d: dict[str, dict[str, Any]] = {}
        for comp in comps:
            row = grouped_d.setdefault(
                comp.cliente_id,
                {
                    "id": comp.cliente_id,
                    "Cliente": clientes.get(comp.cliente_id, "Cliente"),
                    "Facturado": ZERO,
                    "Pendiente": ZERO,
                },
            )
            row["Facturado"] += _dec(comp.total)
            row["Pendiente"] += _dec(comp.saldo_pendiente)
        if tipo == "deuda_clientes":
            rows_deuda = [r for r in grouped_d.values() if r["Pendiente"] > ZERO]
            rows_deuda.sort(key=lambda r: r["Pendiente"], reverse=True)
            return TablaReporteSchema(
                tipo=tipo,
                columns=["Cliente", "Pendiente"],
                rows=_filter_search(rows_deuda, busqueda),
            )
        rows_fd = sorted(grouped_d.values(), key=lambda r: r["Facturado"], reverse=True)
        return TablaReporteSchema(
            tipo=tipo,
            columns=["Cliente", "Facturado", "Pendiente"],
            rows=_filter_search(rows_fd, busqueda),
        )

    def exportar(
        self,
        tipo: str,
        formato: ExportFormato,
        *,
        fecha_desde: date | None = None,
        fecha_hasta: date | None = None,
        cliente_id: str | None = None,
        producto_id: str | None = None,
        vendedor_id: str | None = None,
        modo: ComisionModo = "facturado",
        busqueda: str = "",
    ) -> tuple[bytes, str, str]:
        tabla = self.tabla_reporte(
            tipo,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            cliente_id=cliente_id,
            producto_id=producto_id,
            vendedor_id=vendedor_id,
            modo=modo,
            busqueda=busqueda,
        )
        headers = tabla.columns
        body: list[list[Cell]] = []
        for row in tabla.rows:
            body.append([_cell_value(row.get(col)) for col in headers])
        if formato == "csv":
            return build_csv(headers, body), "text/csv; charset=utf-8", f"{tipo}.csv"
        if formato == "xlsx":
            return (
                build_xlsx(headers, body),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                f"{tipo}.xlsx",
            )
        if formato == "pdf":
            titulo = tipo.replace("_", " ").title()
            return build_pdf(titulo, headers, body), "application/pdf", f"{tipo}.pdf"
        raise bad_request("Formato de export no soportado", "EXPORT_FORMATO")
