"""Acceso a datos del modulo maestros."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.maestros.models import Customer, Product, Supplier


class MaestrosRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    # --- Clientes ---
    def list_customers(self) -> list[Customer]:
        stmt = select(Customer).order_by(Customer.nombre)
        return list(self._db.scalars(stmt).all())

    def get_customer(self, customer_id: str) -> Customer | None:
        return self._db.get(Customer, customer_id)

    def get_customer_by_cuit(self, cuit: str) -> Customer | None:
        return self._db.scalar(select(Customer).where(Customer.cuit == cuit))

    def add_customer(self, customer: Customer) -> Customer:
        self._db.add(customer)
        return customer

    def delete_customer(self, customer: Customer) -> None:
        self._db.delete(customer)

    # --- Productos ---
    def list_products(self) -> list[Product]:
        stmt = select(Product).order_by(Product.nombre)
        return list(self._db.scalars(stmt).all())

    def get_product(self, product_id: str, *, for_update: bool = False) -> Product | None:
        if for_update and self._db.get_bind().dialect.name == "postgresql":
            stmt = select(Product).where(Product.id == product_id).with_for_update()
            return self._db.scalar(stmt)
        return self._db.get(Product, product_id)

    def add_product(self, product: Product) -> Product:
        self._db.add(product)
        return product

    def delete_product(self, product: Product) -> None:
        self._db.delete(product)

    # --- Proveedores ---
    def list_suppliers(self) -> list[Supplier]:
        stmt = select(Supplier).order_by(Supplier.nombre)
        return list(self._db.scalars(stmt).all())

    def get_supplier(self, supplier_id: str) -> Supplier | None:
        return self._db.get(Supplier, supplier_id)

    def get_supplier_by_cuit(self, cuit: str) -> Supplier | None:
        return self._db.scalar(select(Supplier).where(Supplier.cuit == cuit))

    def add_supplier(self, supplier: Supplier) -> Supplier:
        self._db.add(supplier)
        return supplier

    def delete_supplier(self, supplier: Supplier) -> None:
        self._db.delete(supplier)
