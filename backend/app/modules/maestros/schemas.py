"""Esquemas Pydantic del modulo maestros."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.cuit import is_valid_cuit, normalize_cuit


def _validate_optional_cuit(value: str | None) -> str | None:
    normalized = normalize_cuit(value)
    if normalized is None:
        return None
    if not is_valid_cuit(normalized):
        raise ValueError("CUIT inválido")
    return normalized


def _validate_optional_cbu(value: str | None) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if len(digits) != 22:
        raise ValueError("El CBU debe tener 22 dígitos")
    return digits


class CustomerCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    cuit: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None
    dni: str | None = None

    @field_validator("cuit")
    @classmethod
    def _cuit(cls, value: str | None) -> str | None:
        return _validate_optional_cuit(value)


class CustomerUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    cuit: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None
    dni: str | None = None

    @field_validator("cuit")
    @classmethod
    def _cuit(cls, value: str | None) -> str | None:
        return _validate_optional_cuit(value)


class CustomerReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    cuit: str | None
    email: str | None
    telefono: str | None
    direccion: str | None
    dni: str | None = None
    saldo: Decimal
    created_at: datetime
    updated_at: datetime


class ProductCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    codigo: str | None = None
    categoria: str | None = None
    descripcion: str | None = None
    precio: Decimal = Field(default=Decimal("0"), ge=0)
    costo: Decimal = Field(default=Decimal("0"), ge=0)
    stock: Decimal = Field(default=Decimal("0"), ge=0)
    stock_minimo: Decimal = Field(default=Decimal("0"), ge=0)


class ProductUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    codigo: str | None = None
    categoria: str | None = None
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
    costo: Decimal | None = Field(default=None, ge=0)
    stock_minimo: Decimal | None = Field(default=None, ge=0)


class ProductReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    codigo: str | None
    categoria: str | None
    descripcion: str | None
    precio: Decimal
    costo: Decimal
    stock: Decimal
    stock_minimo: Decimal
    created_at: datetime
    updated_at: datetime


class SupplierCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    cuit: str | None = None
    contacto: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None
    banco: str | None = None
    cbu: str | None = None
    alias_cbu: str | None = None
    titular_cuenta: str | None = None

    @field_validator("cuit")
    @classmethod
    def _cuit(cls, value: str | None) -> str | None:
        return _validate_optional_cuit(value)

    @field_validator("cbu")
    @classmethod
    def _cbu(cls, value: str | None) -> str | None:
        return _validate_optional_cbu(value)


class SupplierUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    cuit: str | None = None
    contacto: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None
    banco: str | None = None
    cbu: str | None = None
    alias_cbu: str | None = None
    titular_cuenta: str | None = None

    @field_validator("cuit")
    @classmethod
    def _cuit(cls, value: str | None) -> str | None:
        return _validate_optional_cuit(value)

    @field_validator("cbu")
    @classmethod
    def _cbu(cls, value: str | None) -> str | None:
        return _validate_optional_cbu(value)


class SupplierReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    cuit: str | None
    contacto: str | None
    email: str | None
    telefono: str | None
    direccion: str | None
    banco: str | None
    cbu: str | None
    alias_cbu: str | None
    titular_cuenta: str | None
    saldo: Decimal
    created_at: datetime
    updated_at: datetime


class VendedorCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    email: str | None = None
    telefono: str | None = None
    comision_porcentaje: Decimal = Field(default=Decimal("0"), ge=0)
    activo: bool = True


class VendedorUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = None
    telefono: str | None = None
    comision_porcentaje: Decimal | None = Field(default=None, ge=0)
    activo: bool | None = None


class VendedorReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    email: str | None
    telefono: str | None
    comision_porcentaje: Decimal
    activo: bool
    created_at: datetime
    updated_at: datetime


class CondicionVentaCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    dias_pago: int = Field(default=0, ge=0)
    recargo_porcentaje: Decimal = Field(default=Decimal("0"), ge=0)
    descuento_porcentaje: Decimal = Field(default=Decimal("0"), ge=0)
    activo: bool = True


class CondicionVentaUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    dias_pago: int | None = Field(default=None, ge=0)
    recargo_porcentaje: Decimal | None = Field(default=None, ge=0)
    descuento_porcentaje: Decimal | None = Field(default=None, ge=0)
    activo: bool | None = None


class CondicionVentaReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    dias_pago: int
    recargo_porcentaje: Decimal
    descuento_porcentaje: Decimal
    activo: bool
    created_at: datetime
    updated_at: datetime


class TipoComprobanteCreateSchema(BaseModel):
    codigo: str = Field(min_length=1, max_length=16)
    nombre: str = Field(min_length=1, max_length=255)
    letra: str = Field(default="B", min_length=1, max_length=1)
    afip_codigo: str | None = None
    mueve_stock: bool = False
    mueve_cta_cte: bool = True
    activo: bool = True


class TipoComprobanteUpdateSchema(BaseModel):
    codigo: str | None = None
    nombre: str | None = None
    letra: str | None = None
    afip_codigo: str | None = None
    mueve_stock: bool | None = None
    mueve_cta_cte: bool | None = None
    activo: bool | None = None


class TipoComprobanteReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo: str
    nombre: str
    letra: str
    afip_codigo: str | None
    mueve_stock: bool
    mueve_cta_cte: bool
    activo: bool
    created_at: datetime
    updated_at: datetime


class BonificacionCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    tipo: str = Field(default="porcentaje")
    valor: Decimal = Field(default=Decimal("0"), ge=0)
    aplica_a: str = Field(default="general")
    activo: bool = True


class BonificacionUpdateSchema(BaseModel):
    nombre: str | None = None
    tipo: str | None = None
    valor: Decimal | None = Field(default=None, ge=0)
    aplica_a: str | None = None
    activo: bool | None = None


class BonificacionReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    tipo: str
    valor: Decimal
    aplica_a: str
    activo: bool
    created_at: datetime
    updated_at: datetime

