"""Logica de negocio: comprobantes fiscales y desvinculacion remito."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.exceptions import bad_request, conflict, not_found
from app.modules.contabilidad.service import ContabilidadService
from app.modules.ctacte.service import apply_customer_saldo
from app.modules.inventario.service import InventarioService
from app.modules.maestros.models import Customer
from app.modules.ventas.afip_docs import documento_receptor
from app.modules.ventas.afip_service import AfipEmissionRequest, AfipService
from app.modules.ventas.models import (
    Comprobante,
    EstadoFiscal,
    EstadoRemito,
    Remito,
    RemitoComprobanteVinculo,
)
from app.modules.ventas.operaciones_models import Pedido
from app.modules.ventas.repository import VentasRepository
from app.modules.ventas.schemas import (
    ComprobanteCreateSchema,
    ComprobanteReadSchema,
    DesvincularResultSchema,
    DesvincularSchema,
    EmitirComprobanteSchema,
    NotaCreditoLineaSchema,
    NotaCreditoSchema,
)

_Q = Decimal("0.0001")


def _q(value: object) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    return Decimal(str(value)).quantize(_Q)


def _pedido_nota(
    pendientes: dict[str, Decimal], items: list[NotaCreditoLineaSchema] | None
) -> dict[str, Decimal]:
    if items is None:
        return dict(pendientes)
    pedido: dict[str, Decimal] = {}
    for linea in items:
        pedido[linea.producto_id] = _q(pedido.get(linea.producto_id, Decimal("0")) + linea.cantidad)
    for producto_id, cantidad in pedido.items():
        if producto_id not in pendientes:
            raise bad_request("El producto no está en el comprobante", "NC_ITEM_AJENO")
        if cantidad > pendientes[producto_id]:
            raise bad_request(
                "La cantidad supera lo pendiente de acreditar",
                "NC_CANTIDAD_EXCEDE",
            )
    if not pedido:
        raise bad_request("La nota de crédito no tiene importe", "NC_SIN_PENDIENTE")
    return pedido


class VentasService:
    def __init__(self, db: Session, afip: AfipService | None = None) -> None:
        self._db = db
        self._repo = VentasRepository(db)
        self._afip = afip or AfipService()
        self._inventario = InventarioService(db)

    def _assert_pedido_facturable(self, pedido_id: str | None) -> None:
        if not pedido_id:
            return
        pedido = self._db.get(Pedido, pedido_id)
        if pedido is None:
            raise not_found("Pedido no encontrado", "ORDER_NOT_FOUND")
        if pedido.estado not in ("authorized", "invoiced"):
            raise conflict("El pedido debe estar autorizado", "ORDER_NOT_AUTHORIZED")

    def _tiene_remito_que_ya_desconto(self, comp: Comprobante) -> bool:
        comp_id = comp.id
        pedido_id = comp.pedido_id
        vinculo = self._db.scalar(
            select(RemitoComprobanteVinculo.id).where(
                RemitoComprobanteVinculo.comprobante_id == comp_id,
                RemitoComprobanteVinculo.activo.is_(True),
            )
        )
        if vinculo is not None:
            return True
        if not pedido_id:
            return False
        pedido = self._db.get(Pedido, pedido_id)
        return pedido is not None and bool(pedido.remito_id)

    def _exigir_cliente(self, cliente_id: str) -> Customer:
        customer = self._db.get(Customer, cliente_id)
        if customer is None:
            raise not_found("Cliente no encontrado", "CUSTOMER_NOT_FOUND")
        return customer

    def crear_comprobante_borrador(
        self, data: ComprobanteCreateSchema, user: CurrentUser
    ) -> ComprobanteReadSchema:
        self._assert_pedido_facturable(data.pedido_id)
        total = sum(
            ((i.cantidad * i.precio_unitario).quantize(Decimal("0.0001")) for i in data.items),
            Decimal("0"),
        )
        items_dict = []
        for item in data.items:
            row = item.model_dump(mode="json")
            row["subtotal"] = str(
                (item.cantidad * item.precio_unitario).quantize(Decimal("0.0001"))
            )
            items_dict.append(row)
        numero = self._repo.next_numero_interno()

        comp = self._repo.create_comprobante(
            numero_interno=numero,
            cliente_id=data.cliente_id,
            items=items_dict,
            total=total,
            pedido_id=data.pedido_id,
            pedido_numero=data.pedido_numero,
            observaciones=data.observaciones,
        )
        self._repo.add_audit(
            user_id=user.uid,
            action="comprobante.creado",
            entity_type="comprobante",
            entity_id=str(comp.id),
            payload={"numero_interno": numero, "total": str(total)},
        )
        self._db.commit()
        self._db.refresh(comp)
        return ComprobanteReadSchema.model_validate(comp)

    def _resolver_numero_fiscal(self, punto_venta: int, tipo_comprobante: str, letra: str) -> int:
        if self._afip.modo_real:
            return self._afip.ultimo_autorizado(punto_venta, tipo_comprobante, letra) + 1
        return self._repo.next_numero_fiscal(punto_venta, tipo_comprobante, letra)

    def emitir_comprobante_fiscal(
        self,
        comprobante_id: uuid.UUID,
        data: EmitirComprobanteSchema,
        user: CurrentUser,
    ) -> ComprobanteReadSchema:
        comp = self._repo.get_comprobante(comprobante_id)
        if comp is None:
            raise not_found("Comprobante no encontrado", "COMPROBANTE_NOT_FOUND")
        if comp.bloqueado or comp.cae:
            raise conflict("El comprobante ya tiene CAE", "COMPROBANTE_LOCKED")

        customer = self._exigir_cliente(comp.cliente_id)
        if not self._tiene_remito_que_ya_desconto(comp):
            self._inventario.apply_items_stock_delta(
                items=list(comp.items or []),
                signo=-1,
                tipo="comprobante_venta",
                user_id=user.uid,
                referencia_tipo="comprobante",
                referencia_id=str(comp.id),
                motivo=f"Comprobante {comp.numero_interno}",
                commit=False,
            )

        doc_tipo, doc_nro = documento_receptor(customer.cuit, customer.dni)
        secuencial = self._resolver_numero_fiscal(
            data.punto_venta, data.tipo_comprobante, data.letra
        )
        numero_str = str(secuencial).zfill(8)
        comp.tipo_comprobante = data.tipo_comprobante
        comp.letra = data.letra
        comp.punto_venta = data.punto_venta
        comp.numero_fiscal = numero_str

        afip_result = self._afip.emitir(
            AfipEmissionRequest(
                tipo_comprobante=data.tipo_comprobante,
                letra=data.letra,
                punto_venta=data.punto_venta,
                numero_fiscal=secuencial,
                total=comp.total,
                cliente_id=comp.cliente_id,
                cae_manual=None if data.usar_cae_simulado else data.cae,
                cae_vencimiento_manual=data.cae_vencimiento,
                doc_tipo=doc_tipo,
                doc_nro=doc_nro,
            )
        )

        now = datetime.now(UTC)
        comp.numero_fiscal = afip_result.numero_fiscal or numero_str
        comp.cae = afip_result.cae
        comp.cae_vencimiento = afip_result.cae_vencimiento
        comp.estado_fiscal = EstadoFiscal.EMITIDO.value
        comp.bloqueado = True
        comp.fecha_emision_fiscal = now

        if not comp.cta_cte_impactada and comp.saldo_pendiente > 0:
            apply_customer_saldo(self._db, customer.id, comp.saldo_pendiente)
            comp.cta_cte_impactada = True

        self._repo.add_audit(
            user_id=user.uid,
            action="comprobante.emitido",
            entity_type="comprobante",
            entity_id=str(comp.id),
            payload={
                "cae": afip_result.cae,
                "modo": afip_result.modo,
                "numero_fiscal": afip_result.numero_fiscal,
            },
        )
        ContabilidadService(self._db).post_comprobante_venta(comp, user.uid)
        self._db.commit()
        self._db.refresh(comp)
        return ComprobanteReadSchema.model_validate(comp)

    def _lineas_nota(self, origen: Comprobante, data: NotaCreditoSchema) -> list[dict[str, Any]]:
        origen_items = [dict(item) for item in origen.items or []]
        pendientes: dict[str, Decimal] = {}
        for item in origen_items:
            producto_id = str(item.get("producto_id") or "")
            if not producto_id:
                continue
            pendiente = _q(_q(item.get("cantidad")) - _q(item.get("cantidad_acreditada")))
            if pendiente > 0:
                pendientes[producto_id] = _q(pendientes.get(producto_id, Decimal("0")) + pendiente)
        if not pendientes:
            raise conflict("El comprobante origen ya esta anulado", "ORIGEN_ANULADO")

        pedido = _pedido_nota(pendientes, data.items)
        lineas: list[dict[str, Any]] = []
        restante = dict(pedido)
        for item in origen_items:
            producto_id = str(item.get("producto_id") or "")
            tomar = min(
                _q(_q(item.get("cantidad")) - _q(item.get("cantidad_acreditada"))),
                restante.get(producto_id, Decimal("0")),
            )
            if tomar <= 0:
                continue
            precio = _q(item.get("precio_unitario"))
            lineas.append(
                {
                    "producto_id": producto_id,
                    "cantidad": str(tomar),
                    "precio_unitario": str(precio),
                    "subtotal": str(_q(tomar * precio)),
                    "nombre": item.get("nombre"),
                }
            )
            restante[producto_id] = _q(restante.get(producto_id, Decimal("0")) - tomar)
        return lineas

    def _acreditar_origen(self, origen: Comprobante, lineas: list[dict[str, Any]]) -> bool:
        restante: dict[str, Decimal] = {}
        for linea in lineas:
            producto_id = str(linea.get("producto_id") or "")
            restante[producto_id] = _q(
                restante.get(producto_id, Decimal("0")) + _q(linea.get("cantidad"))
            )
        habia = any(_q(item.get("cantidad_acreditada")) > 0 for item in origen.items or [])
        actualizados: list[dict[str, Any]] = []
        for raw in origen.items or []:
            item = dict(raw)
            producto_id = str(item.get("producto_id") or "")
            tomar = min(
                _q(_q(item.get("cantidad")) - _q(item.get("cantidad_acreditada"))),
                restante.get(producto_id, Decimal("0")),
            )
            if tomar > 0:
                item["cantidad_acreditada"] = str(_q(_q(item.get("cantidad_acreditada")) + tomar))
                restante[producto_id] = _q(restante.get(producto_id, Decimal("0")) - tomar)
            actualizados.append(item)
        origen.items = actualizados
        cubre = all(
            _q(item.get("cantidad_acreditada")) >= _q(item.get("cantidad")) for item in actualizados
        )
        return cubre and not habia

    def _remitos_vinculados(self, origen: Comprobante) -> list[Remito]:
        stmt = select(RemitoComprobanteVinculo).where(
            RemitoComprobanteVinculo.comprobante_id == origen.id,
            RemitoComprobanteVinculo.activo.is_(True),
        )
        remitos: list[Remito] = []
        vistos: set[str] = set()
        for vinculo in self._db.scalars(stmt).all():
            remito = self._repo.get_remito(vinculo.remito_id)
            if remito is None:
                continue
            clave = str(remito.id)
            if clave not in vistos:
                remitos.append(remito)
                vistos.add(clave)
        if origen.pedido_id:
            pedido = self._db.get(Pedido, origen.pedido_id)
            if pedido is not None and pedido.remito_id and pedido.remito_id not in vistos:
                try:
                    extra = self._repo.get_remito(uuid.UUID(str(pedido.remito_id)))
                except ValueError:
                    extra = None
                if extra is not None:
                    remitos.append(extra)
        return remitos

    def _devolver_stock_nc(
        self,
        origen: Comprobante,
        lineas: list[dict[str, Any]],
        user: CurrentUser,
        nota_id: str,
    ) -> list[str]:
        remitos = self._remitos_vinculados(origen)
        if not remitos:
            self._inventario.apply_items_stock_delta(
                items=lineas,
                signo=1,
                tipo="nota_credito",
                user_id=user.uid,
                referencia_tipo="comprobante",
                referencia_id=nota_id,
                motivo=f"Nota de credito {nota_id}",
                commit=False,
            )
            return []

        restante: dict[str, Decimal] = {}
        for linea in lineas:
            producto_id = str(linea.get("producto_id") or "")
            restante[producto_id] = _q(
                restante.get(producto_id, Decimal("0")) + _q(linea.get("cantidad"))
            )
        desvinculados: list[str] = []
        for remito in remitos:
            nuevos: list[dict[str, Any]] = []
            devueltos: list[dict[str, Any]] = []
            for raw in remito.items or []:
                item = dict(raw)
                producto_id = str(item.get("producto_id") or "")
                cantidad = _q(item.get("cantidad"))
                tomar = min(cantidad, restante.get(producto_id, Decimal("0")))
                if tomar > 0:
                    precio = _q(item.get("precio_unitario"))
                    devueltos.append(
                        {
                            "producto_id": producto_id,
                            "cantidad": str(tomar),
                            "precio_unitario": str(precio),
                            "subtotal": str(_q(tomar * precio)),
                            "nombre": item.get("nombre"),
                        }
                    )
                    restante[producto_id] = _q(restante.get(producto_id, Decimal("0")) - tomar)
                    cantidad = _q(cantidad - tomar)
                if cantidad > 0:
                    precio = _q(item.get("precio_unitario"))
                    item["cantidad"] = str(cantidad)
                    item["subtotal"] = str(_q(cantidad * precio))
                    nuevos.append(item)
            if not devueltos:
                continue
            self._inventario.apply_items_stock_delta(
                items=devueltos,
                signo=1,
                tipo="nota_credito",
                user_id=user.uid,
                referencia_tipo="remito",
                referencia_id=str(remito.id),
                motivo=f"Nota de credito {nota_id}",
                commit=False,
            )
            remito.items = nuevos
            remito.total = _q(sum((_q(item.get("subtotal")) for item in nuevos), Decimal("0")))
            if nuevos:
                continue
            for vinculo in self._repo.vinculos_activos_por_remito(remito.id):
                if vinculo.comprobante_id == origen.id:
                    self._repo.desactivar_vinculo(vinculo)
            remito.stock_revertido = True
            remito.estado = EstadoRemito.STOCK_REVERTIDO.value
            if origen.pedido_id:
                pedido = self._db.get(Pedido, origen.pedido_id)
                if pedido is not None and pedido.remito_id == str(remito.id):
                    pedido.remito_id = None
            desvinculados.append(str(remito.id))
        return desvinculados

    def crear_nota_credito(
        self,
        comprobante_origen_id: uuid.UUID,
        data: NotaCreditoSchema,
        user: CurrentUser,
    ) -> ComprobanteReadSchema:
        origen = self._repo.get_comprobante(comprobante_origen_id)
        if origen is None or not origen.cae:
            raise bad_request("Solo comprobantes emitidos pueden recibir NC", "ORIGEN_INVALID")
        if origen.estado_fiscal == EstadoFiscal.ANULADO.value:
            raise conflict("El comprobante origen ya esta anulado", "ORIGEN_ANULADO")
        lineas = self._lineas_nota(origen, data)
        total = _q(sum((_q(linea.get("subtotal")) for linea in lineas), Decimal("0")))
        if total <= 0:
            raise bad_request("La nota de crédito no tiene importe", "NC_SIN_PENDIENTE")
        customer = self._exigir_cliente(origen.cliente_id)
        doc_tipo, doc_nro = documento_receptor(customer.cuit, customer.dni)

        nc = self._repo.create_comprobante(
            numero_interno=self._repo.next_numero_interno(),
            cliente_id=origen.cliente_id,
            items=lineas,
            total=total,
            pedido_id=origen.pedido_id,
            pedido_numero=origen.pedido_numero,
            observaciones=data.motivo,
        )
        nc.es_nota_credito = True
        nc.comprobante_origen_id = origen.id
        nc.saldo_pendiente = Decimal("0")
        secuencial = self._resolver_numero_fiscal(origen.punto_venta, "NC", origen.letra)
        numero_str = str(secuencial).zfill(8)
        nc.tipo_comprobante = "NC"
        nc.letra = origen.letra
        nc.punto_venta = origen.punto_venta
        nc.numero_fiscal = numero_str
        afip_result = self._afip.emitir(
            AfipEmissionRequest(
                tipo_comprobante="NC",
                letra=origen.letra,
                punto_venta=origen.punto_venta,
                numero_fiscal=secuencial,
                total=total,
                cliente_id=origen.cliente_id,
                cae_manual=None,
                doc_tipo=doc_tipo,
                doc_nro=doc_nro,
                cbte_asoc_tipo=origen.tipo_comprobante,
                cbte_asoc_letra=origen.letra,
                cbte_asoc_punto_venta=origen.punto_venta,
                cbte_asoc_numero=int(str(origen.numero_fiscal or "0").lstrip("0") or "0"),
            )
        )
        now = datetime.now(UTC)
        nc.numero_fiscal = afip_result.numero_fiscal or numero_str
        nc.cae = afip_result.cae
        nc.cae_vencimiento = afip_result.cae_vencimiento
        nc.estado_fiscal = EstadoFiscal.EMITIDO.value
        nc.bloqueado = True
        nc.fecha_emision_fiscal = now

        es_total_de_una = self._acreditar_origen(origen, lineas)
        cubre = all(
            _q(item.get("cantidad_acreditada")) >= _q(item.get("cantidad"))
            for item in origen.items or []
        )
        deuda = _q(origen.saldo_pendiente)
        acreditar = min(deuda, total)
        origen.saldo_pendiente = _q(deuda - acreditar)
        if origen.cta_cte_impactada and acreditar > 0:
            apply_customer_saldo(self._db, origen.cliente_id, -acreditar)
        if cubre:
            origen.estado_fiscal = EstadoFiscal.ANULADO.value
            if origen.saldo_pendiente <= 0:
                origen.cta_cte_impactada = False
        desvinculados = self._devolver_stock_nc(origen, lineas, user, str(nc.id))
        self._repo.add_audit(
            user_id=user.uid,
            action="comprobante.nota_credito",
            entity_type="comprobante",
            entity_id=str(nc.id),
            payload={
                "origen_id": str(origen.id),
                "motivo": data.motivo,
                "total": str(total),
                "parcial": not cubre,
                "remitos_desvinculados": desvinculados,
            },
            motivo=data.motivo,
        )
        contabilidad = ContabilidadService(self._db)
        if es_total_de_una:
            contabilidad.post_nota_credito(str(origen.id), user.uid)
        else:
            contabilidad.post_nota_credito_parcial(nc, user.uid)
        self._db.commit()
        self._db.refresh(nc)
        return ComprobanteReadSchema.model_validate(nc)

    def vincular_remito_comprobante(
        self,
        remito_id: uuid.UUID,
        comprobante_id: uuid.UUID,
        user: CurrentUser,
    ) -> None:
        remito = self._repo.get_remito(remito_id)
        comp = self._repo.get_comprobante(comprobante_id)
        if remito is None or comp is None:
            raise not_found("Remito o comprobante no encontrado", "VINCULO_NOT_FOUND")
        if remito.estado != EstadoRemito.EMITIDO.value:
            raise bad_request("Solo remitos emitidos pueden vincularse", "REMITO_INVALID")
        if remito.cliente_id != comp.cliente_id:
            raise bad_request("Cliente distinto entre remito y comprobante", "CLIENTE_MISMATCH")

        if self._repo.vinculo_activo(remito_id, comprobante_id) is None:
            self._repo.crear_vinculo(remito_id, comprobante_id)

        self._repo.add_audit(
            user_id=user.uid,
            action="remito.vinculado",
            entity_type="remito",
            entity_id=str(remito_id),
            payload={"comprobante_id": str(comprobante_id)},
        )
        self._db.commit()

    def desvincular_remito_comprobante(
        self,
        remito_id: uuid.UUID,
        comprobante_id: uuid.UUID,
        data: DesvincularSchema,
        user: CurrentUser,
    ) -> DesvincularResultSchema:
        remito = self._repo.get_remito(remito_id)
        comp = self._repo.get_comprobante(comprobante_id)
        if remito is None or comp is None:
            raise not_found("Remito o comprobante no encontrado", "VINCULO_NOT_FOUND")
        if comp.bloqueado and comp.cae:
            raise conflict(
                "No se puede desvincular comprobante con CAE. Emita NC.",
                "COMPROBANTE_LOCKED",
            )

        vinculo = self._repo.vinculo_activo(remito_id, comprobante_id)
        if vinculo is None:
            raise bad_request("No existe vinculo activo", "VINCULO_INEXISTENTE")

        vinculos_restantes = [
            v for v in self._repo.vinculos_activos_por_remito(remito_id) if v.id != vinculo.id
        ]
        puede_revertir_stock = (
            data.revertir_stock
            and len(vinculos_restantes) == 0
            and not remito.stock_revertido
            and remito.estado == EstadoRemito.EMITIDO.value
        )

        if data.revertir_stock and not puede_revertir_stock and len(vinculos_restantes) > 0:
            raise bad_request(
                "No se puede revertir stock: hay otros comprobantes vinculados",
                "STOCK_REVERT_BLOCKED",
            )

        self._repo.desactivar_vinculo(vinculo)
        stock_revertido = False
        cta_cte_revertida = False
        monto_cta_cte = Decimal("0")

        if data.revertir_cta_cte and comp.cta_cte_impactada:
            monto_cta_cte = comp.saldo_pendiente
            apply_customer_saldo(self._db, comp.cliente_id, -monto_cta_cte)
            comp.cta_cte_impactada = False
            cta_cte_revertida = monto_cta_cte > 0

        if puede_revertir_stock:
            InventarioService(self._db).revertir_remito_stock(
                items=remito.items,
                remito_id=str(remito_id),
                user_id=user.uid,
                motivo=data.motivo,
                commit=False,
            )
            remito.stock_revertido = True
            remito.estado = EstadoRemito.STOCK_REVERTIDO.value
            stock_revertido = True

        self._repo.add_audit(
            user_id=user.uid,
            action="remito.desvinculado",
            entity_type="remito",
            entity_id=str(remito_id),
            payload={
                "comprobante_id": str(comprobante_id),
                "revertir_stock": stock_revertido,
                "revertir_cta_cte": cta_cte_revertida,
                "monto_cta_cte": str(monto_cta_cte),
            },
            motivo=data.motivo,
        )
        self._db.commit()

        return DesvincularResultSchema(
            comprobante_id=comprobante_id,
            remito_id=remito_id,
            stock_revertido=stock_revertido,
            cta_cte_revertida=cta_cte_revertida,
            monto_cta_cte=monto_cta_cte,
        )

    def listar_comprobantes(self) -> list[ComprobanteReadSchema]:
        result: list[ComprobanteReadSchema] = []
        for comp in self._repo.list_comprobantes():
            schema = ComprobanteReadSchema.model_validate(comp)
            activos = [v for v in comp.vinculos_remito if v.activo]
            remito_id = activos[0].remito_id if activos else None
            result.append(schema.model_copy(update={"remito_id": remito_id}))
        return result
