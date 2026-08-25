"""Rutas REST del modulo maestros."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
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
from app.modules.maestros.service import MaestrosService

router = APIRouter(prefix="/maestros", tags=["maestros"])


def _service(db: Session = Depends(get_db)) -> MaestrosService:
    return MaestrosService(db)


@router.get("/clientes", response_model=list[CustomerReadSchema])
def listar_clientes(
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[CustomerReadSchema]:
    return service.list_customers()


@router.post(
    "/clientes",
    response_model=CustomerReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_cliente(
    data: CustomerCreateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> CustomerReadSchema:
    return service.create_customer(data)


@router.patch("/clientes/{customer_id}", response_model=CustomerReadSchema)
def actualizar_cliente(
    customer_id: str,
    data: CustomerUpdateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> CustomerReadSchema:
    return service.update_customer(customer_id, data)


@router.delete("/clientes/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cliente(
    customer_id: str,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_customer(customer_id)


@router.get("/productos", response_model=list[ProductReadSchema])
def listar_productos(
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[ProductReadSchema]:
    return service.list_products()


@router.post(
    "/productos",
    response_model=ProductReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_producto(
    data: ProductCreateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> ProductReadSchema:
    return service.create_product(data)


@router.patch("/productos/{product_id}", response_model=ProductReadSchema)
def actualizar_producto(
    product_id: str,
    data: ProductUpdateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> ProductReadSchema:
    return service.update_product(product_id, data)


@router.delete("/productos/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(
    product_id: str,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_product(product_id)


@router.get("/proveedores", response_model=list[SupplierReadSchema])
def listar_proveedores(
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:read")),
) -> list[SupplierReadSchema]:
    return service.list_suppliers()


@router.post(
    "/proveedores",
    response_model=SupplierReadSchema,
    status_code=status.HTTP_201_CREATED,
)
def crear_proveedor(
    data: SupplierCreateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> SupplierReadSchema:
    return service.create_supplier(data)


@router.patch("/proveedores/{supplier_id}", response_model=SupplierReadSchema)
def actualizar_proveedor(
    supplier_id: str,
    data: SupplierUpdateSchema,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> SupplierReadSchema:
    return service.update_supplier(supplier_id, data)


@router.delete("/proveedores/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_proveedor(
    supplier_id: str,
    service: MaestrosService = Depends(_service),
    _user: CurrentUser = Depends(require_permission("maestros:write")),
) -> None:
    service.delete_supplier(supplier_id)
