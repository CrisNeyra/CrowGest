"""CRUD de maestros comerciales (vendedores, condiciones, tipos, bonificaciones)."""

from __future__ import annotations

import uuid
from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.modules.maestros.models import Bonificacion, CondicionVenta, TipoComprobante, Vendedor
from app.modules.maestros.schemas import (
    BonificacionCreateSchema,
    BonificacionReadSchema,
    BonificacionUpdateSchema,
    CondicionVentaCreateSchema,
    CondicionVentaReadSchema,
    CondicionVentaUpdateSchema,
    TipoComprobanteCreateSchema,
    TipoComprobanteReadSchema,
    TipoComprobanteUpdateSchema,
    VendedorCreateSchema,
    VendedorReadSchema,
    VendedorUpdateSchema,
)

T = TypeVar("T")


class ComercialService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def _list(self, model: type[T], order_col: Any) -> list[T]:
        return list(self._db.scalars(select(model).order_by(order_col)).all())

    def _get(self, model: type[T], item_id: str, code: str) -> T:
        row = self._db.get(model, item_id)
        if row is None:
            raise not_found("Registro no encontrado", code)
        return row

    def _create(self, instance: T) -> T:
        self._db.add(instance)
        self._db.commit()
        self._db.refresh(instance)
        return instance

    def _update(self, row: T, data: BaseModel) -> T:
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(row, key, value)
        self._db.commit()
        self._db.refresh(row)
        return row

    def _delete(self, row: T) -> None:
        self._db.delete(row)
        self._db.commit()

    def list_vendedores(self) -> list[VendedorReadSchema]:
        return [VendedorReadSchema.model_validate(r) for r in self._list(Vendedor, Vendedor.nombre)]

    def create_vendedor(self, data: VendedorCreateSchema) -> VendedorReadSchema:
        row = self._create(
            Vendedor(id=str(uuid.uuid4()), **data.model_dump())
        )
        return VendedorReadSchema.model_validate(row)

    def update_vendedor(self, item_id: str, data: VendedorUpdateSchema) -> VendedorReadSchema:
        row = self._update(self._get(Vendedor, item_id, "VENDEDOR_NOT_FOUND"), data)
        return VendedorReadSchema.model_validate(row)

    def delete_vendedor(self, item_id: str) -> None:
        self._delete(self._get(Vendedor, item_id, "VENDEDOR_NOT_FOUND"))

    def list_condiciones(self) -> list[CondicionVentaReadSchema]:
        return [
            CondicionVentaReadSchema.model_validate(r)
            for r in self._list(CondicionVenta, CondicionVenta.nombre)
        ]

    def create_condicion(self, data: CondicionVentaCreateSchema) -> CondicionVentaReadSchema:
        row = self._create(CondicionVenta(id=str(uuid.uuid4()), **data.model_dump()))
        return CondicionVentaReadSchema.model_validate(row)

    def update_condicion(
        self, item_id: str, data: CondicionVentaUpdateSchema
    ) -> CondicionVentaReadSchema:
        row = self._update(self._get(CondicionVenta, item_id, "CONDICION_NOT_FOUND"), data)
        return CondicionVentaReadSchema.model_validate(row)

    def delete_condicion(self, item_id: str) -> None:
        self._delete(self._get(CondicionVenta, item_id, "CONDICION_NOT_FOUND"))

    def list_tipos(self) -> list[TipoComprobanteReadSchema]:
        return [
            TipoComprobanteReadSchema.model_validate(r)
            for r in self._list(TipoComprobante, TipoComprobante.codigo)
        ]

    def create_tipo(self, data: TipoComprobanteCreateSchema) -> TipoComprobanteReadSchema:
        payload = data.model_dump()
        payload["codigo"] = payload["codigo"].upper()
        row = self._create(TipoComprobante(id=str(uuid.uuid4()), **payload))
        return TipoComprobanteReadSchema.model_validate(row)

    def update_tipo(
        self, item_id: str, data: TipoComprobanteUpdateSchema
    ) -> TipoComprobanteReadSchema:
        payload = data.model_dump(exclude_unset=True)
        if "codigo" in payload and payload["codigo"]:
            payload["codigo"] = str(payload["codigo"]).upper()
        row = self._get(TipoComprobante, item_id, "TIPO_NOT_FOUND")
        for key, value in payload.items():
            setattr(row, key, value)
        self._db.commit()
        self._db.refresh(row)
        return TipoComprobanteReadSchema.model_validate(row)

    def delete_tipo(self, item_id: str) -> None:
        self._delete(self._get(TipoComprobante, item_id, "TIPO_NOT_FOUND"))

    def list_bonificaciones(self) -> list[BonificacionReadSchema]:
        return [
            BonificacionReadSchema.model_validate(r)
            for r in self._list(Bonificacion, Bonificacion.nombre)
        ]

    def create_bonificacion(self, data: BonificacionCreateSchema) -> BonificacionReadSchema:
        row = self._create(Bonificacion(id=str(uuid.uuid4()), **data.model_dump()))
        return BonificacionReadSchema.model_validate(row)

    def update_bonificacion(
        self, item_id: str, data: BonificacionUpdateSchema
    ) -> BonificacionReadSchema:
        row = self._update(self._get(Bonificacion, item_id, "BONIF_NOT_FOUND"), data)
        return BonificacionReadSchema.model_validate(row)

    def delete_bonificacion(self, item_id: str) -> None:
        self._delete(self._get(Bonificacion, item_id, "BONIF_NOT_FOUND"))
