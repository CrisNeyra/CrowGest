"""Logica de negocio del modulo maestros."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import conflict, not_found
from app.modules.maestros.models import Customer, Product, Supplier
from app.modules.maestros.repository import MaestrosRepository
from app.modules.maestros.schemas import (
    CustomerCreateSchema,
    CustomerReadSchema,
    CustomerUpdateSchema,
    ProductCreateSchema,
    ProductReadSchema,
    ProductUpdateSchema,
    SupplierCreateSchema,
    SupplierReadSchema,
    SupplierUpdateSchema,
)


class MaestrosService:
    def __init__(self, db: Session) -> None:
        self._repo = MaestrosRepository(db)
        self._db = db

    # --- Clientes ---
    def list_customers(self) -> list[CustomerReadSchema]:
        return [CustomerReadSchema.model_validate(c) for c in self._repo.list_customers()]

    def _assert_customer_cuit_free(self, cuit: str | None, exclude_id: str | None = None) -> None:
        if not cuit:
            return
        existing = self._repo.get_customer_by_cuit(cuit)
        if existing is not None and existing.id != exclude_id:
            raise conflict("Ya existe un cliente con ese CUIT", "CUIT_DUPLICATE")

    def _assert_supplier_cuit_free(self, cuit: str | None, exclude_id: str | None = None) -> None:
        if not cuit:
            return
        existing = self._repo.get_supplier_by_cuit(cuit)
        if existing is not None and existing.id != exclude_id:
            raise conflict("Ya existe un proveedor con ese CUIT", "CUIT_DUPLICATE")

    def create_customer(self, data: CustomerCreateSchema) -> CustomerReadSchema:
        self._assert_customer_cuit_free(data.cuit)
        customer = Customer(
            id=str(uuid.uuid4()),
            nombre=data.nombre,
            cuit=data.cuit,
            email=data.email,
            telefono=data.telefono,
            direccion=data.direccion,
            dni=data.dni,
            saldo=Decimal("0"),
        )
        self._repo.add_customer(customer)
        self._db.commit()
        self._db.refresh(customer)
        return CustomerReadSchema.model_validate(customer)

    def update_customer(self, customer_id: str, data: CustomerUpdateSchema) -> CustomerReadSchema:
        customer = self._repo.get_customer(customer_id)
        if customer is None:
            raise not_found("Cliente no encontrado", "CUSTOMER_NOT_FOUND")
        updates = data.model_dump(exclude_unset=True)
        if "cuit" in updates:
            self._assert_customer_cuit_free(updates["cuit"], exclude_id=customer_id)
        for key, value in updates.items():
            setattr(customer, key, value)
        self._db.commit()
        self._db.refresh(customer)
        return CustomerReadSchema.model_validate(customer)

    def delete_customer(self, customer_id: str) -> None:
        customer = self._repo.get_customer(customer_id)
        if customer is None:
            raise not_found("Cliente no encontrado", "CUSTOMER_NOT_FOUND")
        self._repo.delete_customer(customer)
        self._db.commit()

    # --- Productos ---
    def list_products(self) -> list[ProductReadSchema]:
        return [ProductReadSchema.model_validate(p) for p in self._repo.list_products()]

    def create_product(self, data: ProductCreateSchema) -> ProductReadSchema:
        product = Product(
            id=str(uuid.uuid4()),
            nombre=data.nombre,
            codigo=data.codigo,
            categoria=data.categoria,
            descripcion=data.descripcion,
            precio=data.precio,
            costo=data.costo,
            stock=data.stock,
            stock_minimo=data.stock_minimo,
        )
        self._repo.add_product(product)
        self._db.commit()
        self._db.refresh(product)
        return ProductReadSchema.model_validate(product)

    def update_product(self, product_id: str, data: ProductUpdateSchema) -> ProductReadSchema:
        product = self._repo.get_product(product_id)
        if product is None:
            raise not_found("Producto no encontrado", "PRODUCT_NOT_FOUND")
        updates = data.model_dump(exclude_unset=True)
        updates.pop("stock", None)
        for key, value in updates.items():
            setattr(product, key, value)
        self._db.commit()
        self._db.refresh(product)
        return ProductReadSchema.model_validate(product)

    def delete_product(self, product_id: str) -> None:
        product = self._repo.get_product(product_id)
        if product is None:
            raise not_found("Producto no encontrado", "PRODUCT_NOT_FOUND")
        self._repo.delete_product(product)
        self._db.commit()

    # --- Proveedores ---
    def list_suppliers(self) -> list[SupplierReadSchema]:
        return [SupplierReadSchema.model_validate(s) for s in self._repo.list_suppliers()]

    def create_supplier(self, data: SupplierCreateSchema) -> SupplierReadSchema:
        self._assert_supplier_cuit_free(data.cuit)
        supplier = Supplier(
            id=str(uuid.uuid4()),
            nombre=data.nombre,
            cuit=data.cuit,
            contacto=data.contacto,
            email=data.email,
            telefono=data.telefono,
            direccion=data.direccion,
            banco=data.banco,
            cbu=data.cbu,
            alias_cbu=data.alias_cbu,
            titular_cuenta=data.titular_cuenta,
            saldo=Decimal("0"),
        )
        self._repo.add_supplier(supplier)
        self._db.commit()
        self._db.refresh(supplier)
        return SupplierReadSchema.model_validate(supplier)

    def update_supplier(self, supplier_id: str, data: SupplierUpdateSchema) -> SupplierReadSchema:
        supplier = self._repo.get_supplier(supplier_id)
        if supplier is None:
            raise not_found("Proveedor no encontrado", "SUPPLIER_NOT_FOUND")
        updates = data.model_dump(exclude_unset=True)
        if "cuit" in updates:
            self._assert_supplier_cuit_free(updates["cuit"], exclude_id=supplier_id)
        for key, value in updates.items():
            setattr(supplier, key, value)
        self._db.commit()
        self._db.refresh(supplier)
        return SupplierReadSchema.model_validate(supplier)

    def delete_supplier(self, supplier_id: str) -> None:
        supplier = self._repo.get_supplier(supplier_id)
        if supplier is None:
            raise not_found("Proveedor no encontrado", "SUPPLIER_NOT_FOUND")
        self._repo.delete_supplier(supplier)
        self._db.commit()
