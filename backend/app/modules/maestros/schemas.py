"""Esquemas Pydantic del modulo maestros."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CustomerCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class CustomerUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class CustomerReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    email: str | None
    telefono: str | None
    direccion: str | None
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
    stock: int = Field(default=0, ge=0)
    stock_minimo: int = Field(default=0, ge=0)


class ProductUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    codigo: str | None = None
    categoria: str | None = None
    descripcion: str | None = None
    precio: Decimal | None = Field(default=None, ge=0)
    costo: Decimal | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
    stock_minimo: int | None = Field(default=None, ge=0)


class ProductReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    codigo: str | None
    categoria: str | None
    descripcion: str | None
    precio: Decimal
    costo: Decimal
    stock: int
    stock_minimo: int
    created_at: datetime
    updated_at: datetime


class SupplierCreateSchema(BaseModel):
    nombre: str = Field(min_length=1, max_length=255)
    contacto: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class SupplierUpdateSchema(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=255)
    contacto: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class SupplierReadSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    contacto: str | None
    email: str | None
    telefono: str | None
    direccion: str | None
    saldo: Decimal
    created_at: datetime
    updated_at: datetime
