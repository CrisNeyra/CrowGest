"""Motor de partida doble, libros e imputaciones automaticas."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import bad_request, conflict, not_found
from app.core.sequence_model import next_document_numero
from app.modules.compras.models import ComprobanteProveedor
from app.modules.contabilidad.models import Asiento, AsientoLinea, CuentaContable, PeriodoContable
from app.modules.contabilidad.schemas import (
    AsientoCreateSchema,
    AsientoReadSchema,
    BalanceRowSchema,
    CuentaReadSchema,
    IvaRowSchema,
    LineaCreateSchema,
    LineaReadSchema,
    MayorRowSchema,
    PeriodoReadSchema,
)
from app.modules.contabilidad.seed import (
    CODIGO_BANCOS,
    CODIGO_CAJA,
    CODIGO_COMPRAS,
    CODIGO_DEUDORES,
    CODIGO_GASTOS,
    CODIGO_INGRESOS,
    CODIGO_IVA_CREDITO,
    CODIGO_IVA_DEBITO,
    CODIGO_PROVEEDORES,
    CODIGO_VENTAS,
    PLAN_PYME,
)
from app.modules.maestros.models import Supplier
from app.modules.tesoreria.models import CuentaTesoreria
from app.modules.ventas.models import Comprobante, EstadoFiscal

Q = Decimal("0.0001")
IVA_21 = Decimal("0.21")
MIN_LINEAS_ASIENTO = 2


def split_iva(total: Decimal, letra: str | None) -> tuple[Decimal, Decimal]:
    monto = Decimal(str(total)).quantize(Q)
    if (letra or "B").upper() == "C":
        return monto, Decimal("0")
    neto = (monto / (Decimal("1") + IVA_21)).quantize(Q)
    return neto, (monto - neto).quantize(Q)


class ContabilidadService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def ensure_plan(self) -> None:
        exists = self._db.scalar(select(CuentaContable.id).limit(1))
        if exists:
            return
        for codigo, nombre, tipo, imputable in PLAN_PYME:
            self._db.add(
                CuentaContable(
                    id=str(uuid.uuid4()),
                    codigo=codigo,
                    nombre=nombre,
                    tipo=tipo,
                    imputable=imputable,
                    activa=True,
                )
            )
        self._db.flush()

    def ensure_periodo(self) -> PeriodoContable:
        abierto = self._db.scalar(
            select(PeriodoContable).where(PeriodoContable.estado == "abierto")
        )
        if abierto is not None:
            return abierto
        year = datetime.now(UTC).year
        periodo = PeriodoContable(
            id=str(uuid.uuid4()),
            nombre=f"Ejercicio {year}",
            anio=year,
            estado="abierto",
        )
        self._db.add(periodo)
        self._db.flush()
        return periodo

    def list_cuentas(self) -> list[CuentaReadSchema]:
        self.ensure_plan()
        rows = self._db.scalars(select(CuentaContable).order_by(CuentaContable.codigo)).all()
        return [CuentaReadSchema.model_validate(r) for r in rows]

    def list_periodos(self) -> list[PeriodoReadSchema]:
        self.ensure_periodo()
        rows = self._db.scalars(select(PeriodoContable).order_by(PeriodoContable.anio.desc())).all()
        return [PeriodoReadSchema.model_validate(r) for r in rows]

    def cerrar_periodo(self, periodo_id: str) -> PeriodoReadSchema:
        periodo = self._db.get(PeriodoContable, periodo_id)
        if periodo is None:
            raise not_found("Periodo no encontrado", "PERIODO_NOT_FOUND")
        if periodo.estado == "cerrado":
            raise bad_request("El periodo ya esta cerrado", "PERIODO_CERRADO")
        periodo.estado = "cerrado"
        self._db.commit()
        self._db.refresh(periodo)
        return PeriodoReadSchema.model_validate(periodo)

    def _cuenta_por_codigo(self, codigo: str) -> CuentaContable:
        self.ensure_plan()
        row = self._db.scalar(select(CuentaContable).where(CuentaContable.codigo == codigo))
        if row is None:
            raise not_found(f"Cuenta {codigo} no encontrada", "CUENTA_NOT_FOUND")
        if not row.imputable or not row.activa:
            raise bad_request(f"La cuenta {codigo} no es imputable", "CUENTA_NO_IMPUTABLE")
        return row

    def _resolve_cuenta(self, linea: LineaCreateSchema) -> CuentaContable:
        if linea.cuenta_id:
            row = self._db.get(CuentaContable, linea.cuenta_id)
            if row is None:
                raise not_found("Cuenta no encontrada", "CUENTA_NOT_FOUND")
            return row
        if linea.cuenta_codigo:
            return self._cuenta_por_codigo(linea.cuenta_codigo)
        raise bad_request("Indique cuenta_id o cuenta_codigo", "CUENTA_REQUERIDA")

    def _asiento_existente(self, origen_tipo: str, origen_id: str) -> Asiento | None:
        return self._db.scalar(
            select(Asiento).where(
                Asiento.origen_tipo == origen_tipo,
                Asiento.origen_id == origen_id,
                Asiento.es_estorno.is_(False),
            )
        )

    def _to_read(self, asiento: Asiento) -> AsientoReadSchema:
        lineas: list[LineaReadSchema] = []
        for lin in asiento.lineas:
            cuenta = lin.cuenta
            if cuenta is None:
                cuenta = self._db.get(CuentaContable, lin.cuenta_id)
            lineas.append(
                LineaReadSchema(
                    id=lin.id,
                    cuenta_id=lin.cuenta_id,
                    detalle=lin.detalle,
                    debe=lin.debe,
                    haber=lin.haber,
                    orden=lin.orden,
                    cuenta_codigo=cuenta.codigo if cuenta else None,
                    cuenta_nombre=cuenta.nombre if cuenta else None,
                )
            )
        return AsientoReadSchema(
            id=asiento.id,
            numero=asiento.numero,
            fecha=asiento.fecha,
            concepto=asiento.concepto,
            origen_tipo=asiento.origen_tipo,
            origen_id=asiento.origen_id,
            es_estorno=asiento.es_estorno,
            asiento_origen_id=asiento.asiento_origen_id,
            periodo_id=asiento.periodo_id,
            lineas=lineas,
        )

    def registrar_asiento(
        self,
        data: AsientoCreateSchema,
        user_id: str | None = None,
        *,
        commit: bool = True,
        es_estorno: bool = False,
        asiento_origen_id: str | None = None,
    ) -> AsientoReadSchema:
        periodo = self.ensure_periodo()
        if periodo.estado != "abierto":
            raise conflict("El ejercicio esta cerrado", "PERIODO_CERRADO")
        if len(data.lineas) < MIN_LINEAS_ASIENTO:
            raise bad_request("El asiento requiere al menos dos lineas", "ASIENTO_LINEAS")

        debe = sum((Decimal(str(lin.debe)) for lin in data.lineas), Decimal("0")).quantize(Q)
        haber = sum((Decimal(str(lin.haber)) for lin in data.lineas), Decimal("0")).quantize(Q)
        if debe != haber:
            raise bad_request("El asiento no balancea (debe != haber)", "ASIENTO_DESBALANCEADO")
        if debe <= 0:
            raise bad_request("El asiento no puede ser cero", "ASIENTO_CERO")

        for lin in data.lineas:
            if Decimal(str(lin.debe)) > 0 and Decimal(str(lin.haber)) > 0:
                raise bad_request("Una linea no puede tener debe y haber", "LINEA_DOBLE")

        asiento = Asiento(
            id=str(uuid.uuid4()),
            numero=next_document_numero(self._db, "ASI", "ASI", column=Asiento.numero),
            concepto=data.concepto,
            origen_tipo=data.origen_tipo,
            origen_id=data.origen_id,
            es_estorno=es_estorno,
            asiento_origen_id=asiento_origen_id,
            periodo_id=periodo.id,
            created_by=user_id,
            fecha=datetime.now(UTC),
        )
        self._db.add(asiento)
        self._db.flush()
        for idx, lin in enumerate(data.lineas):
            cuenta = self._resolve_cuenta(lin)
            self._db.add(
                AsientoLinea(
                    id=str(uuid.uuid4()),
                    asiento_id=asiento.id,
                    cuenta_id=cuenta.id,
                    detalle=lin.detalle,
                    debe=Decimal(str(lin.debe)).quantize(Q),
                    haber=Decimal(str(lin.haber)).quantize(Q),
                    orden=idx,
                )
            )
        self._db.flush()
        if commit:
            self._db.commit()
            self._db.refresh(asiento)
        loaded = self._db.scalar(
            select(Asiento)
            .options(selectinload(Asiento.lineas).selectinload(AsientoLinea.cuenta))
            .where(Asiento.id == asiento.id)
        )
        if loaded is None:
            raise not_found("Asiento no encontrado", "ASIENTO_NOT_FOUND")
        return self._to_read(loaded)

    def list_asientos(self) -> list[AsientoReadSchema]:
        self.ensure_plan()
        self.ensure_periodo()
        rows = self._db.scalars(
            select(Asiento)
            .options(selectinload(Asiento.lineas).selectinload(AsientoLinea.cuenta))
            .order_by(Asiento.fecha.desc(), Asiento.numero.desc())
        ).all()
        return [self._to_read(row) for row in rows]

    def estornar(
        self,
        origen_tipo: str,
        origen_id: str,
        user_id: str | None = None,
    ) -> AsientoReadSchema | None:
        origen = self._asiento_existente(origen_tipo, origen_id)
        if origen is None:
            return None
        ya = self._db.scalar(
            select(Asiento).where(
                Asiento.asiento_origen_id == origen.id,
                Asiento.es_estorno.is_(True),
            )
        )
        if ya is not None:
            return self._to_read(ya)
        lineas = self._db.scalars(
            select(AsientoLinea).where(AsientoLinea.asiento_id == origen.id)
        ).all()
        cuentas = {c.id: c for c in self._db.scalars(select(CuentaContable)).all()}
        payload = AsientoCreateSchema(
            concepto=f"Estorno {origen.numero}",
            origen_tipo=f"{origen_tipo}_estorno",
            origen_id=origen_id,
            lineas=[
                LineaCreateSchema(
                    cuenta_id=lin.cuenta_id,
                    cuenta_codigo=cuentas[lin.cuenta_id].codigo,
                    detalle=lin.detalle,
                    debe=lin.haber,
                    haber=lin.debe,
                )
                for lin in lineas
            ],
        )
        return self.registrar_asiento(
            payload,
            user_id,
            commit=False,
            es_estorno=True,
            asiento_origen_id=origen.id,
        )

    def _lineas_simple(
        self, pares: list[tuple[str, Decimal, Decimal, str]]
    ) -> list[LineaCreateSchema]:
        return [
            LineaCreateSchema(cuenta_codigo=codigo, debe=debe, haber=haber, detalle=detalle)
            for codigo, debe, haber, detalle in pares
            if debe > 0 or haber > 0
        ]

    def post_comprobante_venta(
        self, comprobante: Any, user_id: str | None = None
    ) -> AsientoReadSchema | None:
        origen_id = str(comprobante.id)
        if self._asiento_existente("comprobante_venta", origen_id):
            return None
        total = Decimal(str(comprobante.total))
        neto, iva = split_iva(total, getattr(comprobante, "letra", "B"))
        numero = getattr(comprobante, "numero_fiscal", None) or getattr(
            comprobante, "numero_interno", origen_id
        )
        return self.registrar_asiento(
            AsientoCreateSchema(
                concepto=f"Venta {numero}",
                origen_tipo="comprobante_venta",
                origen_id=origen_id,
                lineas=self._lineas_simple(
                    [
                        (CODIGO_DEUDORES, total, Decimal("0"), "Deudores"),
                        (CODIGO_VENTAS, Decimal("0"), neto, "Ventas netas"),
                        (CODIGO_IVA_DEBITO, Decimal("0"), iva, "IVA debito"),
                    ]
                ),
            ),
            user_id,
            commit=False,
        )

    def post_nota_credito(
        self, origen_comprobante_id: str, user_id: str | None = None
    ) -> AsientoReadSchema | None:
        return self.estornar("comprobante_venta", origen_comprobante_id, user_id)

    def post_nota_credito_parcial(
        self, nota: Any, user_id: str | None = None
    ) -> AsientoReadSchema | None:
        origen_id = str(nota.id)
        if self._asiento_existente("nota_credito", origen_id):
            return None
        total = Decimal(str(nota.total))
        neto, iva = split_iva(total, getattr(nota, "letra", "B"))
        numero = getattr(nota, "numero_fiscal", None) or origen_id
        return self.registrar_asiento(
            AsientoCreateSchema(
                concepto=f"NC {numero}",
                origen_tipo="nota_credito",
                origen_id=origen_id,
                lineas=self._lineas_simple(
                    [
                        (CODIGO_VENTAS, neto, Decimal("0"), "Ventas"),
                        (CODIGO_IVA_DEBITO, iva, Decimal("0"), "IVA debito"),
                        (CODIGO_DEUDORES, Decimal("0"), total, "Deudores"),
                    ]
                ),
            ),
            user_id,
            commit=False,
        )

    def post_comprobante_compra(
        self, comprobante: Any, user_id: str | None = None
    ) -> AsientoReadSchema | None:
        origen_id = str(comprobante.id)
        if self._asiento_existente("comprobante_compra", origen_id):
            return None
        total = Decimal(str(comprobante.total))
        letra = "A" if str(getattr(comprobante, "tipo", "FA")).upper().startswith("F") else "B"
        neto, iva = split_iva(total, letra)
        return self.registrar_asiento(
            AsientoCreateSchema(
                concepto=f"Compra {comprobante.numero}",
                origen_tipo="comprobante_compra",
                origen_id=origen_id,
                lineas=self._lineas_simple(
                    [
                        (CODIGO_COMPRAS, neto, Decimal("0"), "Compras"),
                        (CODIGO_IVA_CREDITO, iva, Decimal("0"), "IVA credito"),
                        (CODIGO_PROVEEDORES, Decimal("0"), total, "Proveedores"),
                    ]
                ),
            ),
            user_id,
            commit=False,
        )

    def post_pago(self, pago: Any, user_id: str | None = None) -> AsientoReadSchema | None:
        origen_id = str(pago.id)
        if self._asiento_existente("pago", origen_id):
            return None
        monto = Decimal(str(pago.monto))
        tesoreria = (
            CODIGO_CAJA if str(getattr(pago, "metodo", "")).lower() == "efectivo" else CODIGO_BANCOS
        )
        if pago.cliente_id:
            pares = [
                (tesoreria, monto, Decimal("0"), "Cobro"),
                (CODIGO_DEUDORES, Decimal("0"), monto, "Cancelacion deudores"),
            ]
            concepto = "Cobro cliente"
        else:
            pares = [
                (CODIGO_PROVEEDORES, monto, Decimal("0"), "Cancelacion proveedores"),
                (tesoreria, Decimal("0"), monto, "Pago"),
            ]
            concepto = "Pago proveedor"
        return self.registrar_asiento(
            AsientoCreateSchema(
                concepto=concepto,
                origen_tipo="pago",
                origen_id=origen_id,
                lineas=self._lineas_simple(pares),
            ),
            user_id,
            commit=False,
        )

    def post_movimiento_tesoreria(
        self, movimiento: Any, user_id: str | None = None
    ) -> AsientoReadSchema | None:
        origen_id = str(movimiento.id)
        if self._asiento_existente("movimiento_tesoreria", origen_id):
            return None
        monto = Decimal(str(movimiento.monto))
        cuenta_tes = self._db.get(CuentaTesoreria, movimiento.cuenta_id)
        tesoreria = (
            CODIGO_CAJA
            if cuenta_tes is not None and str(cuenta_tes.tipo).lower() == "caja"
            else CODIGO_BANCOS
        )
        if movimiento.tipo == "ingreso":
            pares = [
                (tesoreria, monto, Decimal("0"), movimiento.concepto or "Ingreso"),
                (CODIGO_INGRESOS, Decimal("0"), monto, "Ingresos varios"),
            ]
        else:
            pares = [
                (CODIGO_GASTOS, monto, Decimal("0"), movimiento.concepto or "Egreso"),
                (tesoreria, Decimal("0"), monto, "Egreso tesoreria"),
            ]
        return self.registrar_asiento(
            AsientoCreateSchema(
                concepto=movimiento.concepto or f"Tesoreria {movimiento.tipo}",
                origen_tipo="movimiento_tesoreria",
                origen_id=origen_id,
                lineas=self._lineas_simple(pares),
            ),
            user_id,
            commit=False,
        )

    def mayor(self, cuenta_codigo: str) -> list[MayorRowSchema]:
        cuenta = self._cuenta_por_codigo(cuenta_codigo)
        lineas = self._db.scalars(
            select(AsientoLinea)
            .join(Asiento)
            .where(AsientoLinea.cuenta_id == cuenta.id)
            .order_by(Asiento.fecha, Asiento.numero, AsientoLinea.orden)
        ).all()
        saldo = Decimal("0")
        out: list[MayorRowSchema] = []
        for lin in lineas:
            asiento = self._db.get(Asiento, lin.asiento_id)
            if asiento is None:
                continue
            saldo = (saldo + lin.debe - lin.haber).quantize(Q)
            out.append(
                MayorRowSchema(
                    fecha=asiento.fecha,
                    asiento_numero=asiento.numero,
                    concepto=asiento.concepto,
                    debe=lin.debe,
                    haber=lin.haber,
                    saldo=saldo,
                )
            )
        return out

    def balance(self) -> list[BalanceRowSchema]:
        self.ensure_plan()
        cuentas = self._db.scalars(select(CuentaContable).order_by(CuentaContable.codigo)).all()
        lineas = self._db.scalars(select(AsientoLinea)).all()
        acc: dict[str, tuple[Decimal, Decimal]] = {}
        for lin in lineas:
            debe, haber = acc.get(lin.cuenta_id, (Decimal("0"), Decimal("0")))
            acc[lin.cuenta_id] = (debe + lin.debe, haber + lin.haber)
        rows: list[BalanceRowSchema] = []
        for cuenta in cuentas:
            if not cuenta.imputable:
                continue
            debe, haber = acc.get(cuenta.id, (Decimal("0"), Decimal("0")))
            rows.append(
                BalanceRowSchema(
                    cuenta_id=cuenta.id,
                    codigo=cuenta.codigo,
                    nombre=cuenta.nombre,
                    tipo=cuenta.tipo,
                    debe=debe,
                    haber=haber,
                    saldo=(debe - haber).quantize(Q),
                )
            )
        return rows

    def libro_iva_ventas(self) -> list[IvaRowSchema]:
        rows = self._db.scalars(
            select(Comprobante).where(Comprobante.estado_fiscal == EstadoFiscal.EMITIDO.value)
        ).all()
        out: list[IvaRowSchema] = []
        for comp in rows:
            neto, iva = split_iva(Decimal(str(comp.total)), comp.letra)
            signo = Decimal("-1") if comp.es_nota_credito else Decimal("1")
            out.append(
                IvaRowSchema(
                    fecha=comp.fecha_emision_fiscal or comp.created_at,
                    tipo="NC" if comp.es_nota_credito else comp.tipo_comprobante,
                    numero=comp.numero_fiscal or comp.numero_interno,
                    contraparte=comp.cliente_id,
                    neto=neto * signo,
                    iva=iva * signo,
                    total=Decimal(str(comp.total)) * signo,
                    alicuota=Decimal("0") if (comp.letra or "").upper() == "C" else Decimal("21"),
                )
            )
        return sorted(out, key=lambda r: r.fecha, reverse=True)

    def libro_iva_compras(self) -> list[IvaRowSchema]:
        rows = self._db.scalars(select(ComprobanteProveedor)).all()
        out: list[IvaRowSchema] = []
        for comp in rows:
            neto, iva = split_iva(Decimal(str(comp.total)), "A")
            proveedor = self._db.get(Supplier, comp.proveedor_id)
            out.append(
                IvaRowSchema(
                    fecha=comp.created_at,
                    tipo=comp.tipo,
                    numero=comp.numero,
                    contraparte=proveedor.nombre if proveedor else comp.proveedor_id,
                    neto=neto,
                    iva=iva,
                    total=Decimal(str(comp.total)),
                    alicuota=Decimal("21"),
                )
            )
        return sorted(out, key=lambda r: r.fecha, reverse=True)
