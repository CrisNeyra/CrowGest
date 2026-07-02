#!/usr/bin/env python3
"""Importa un export JSON de Firestore hacia tablas PostgreSQL de CrowGest.

Uso:
    uv run python scripts/migrate_firestore_to_pg.py --input export.json

El export debe ser un objeto JSON con claves por coleccion (clientes, productos, etc.).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Permite ejecutar desde backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from app.core.db import SessionLocal, engine
from app.core.db import Base
import app.modules.maestros.models  # noqa: F401
import app.modules.ventas.models  # noqa: F401


def _ensure_tables() -> None:
    Base.metadata.create_all(bind=engine)


def migrate_maestros(db: Session, payload: dict) -> None:
    from decimal import Decimal

    from app.modules.maestros.models import Customer, Product, Supplier

    for row in payload.get("clientes", []):
        db.merge(
            Customer(
                id=row["id"],
                nombre=row.get("nombre", ""),
                email=row.get("email"),
                telefono=row.get("telefono"),
                direccion=row.get("direccion"),
                saldo=Decimal(str(row.get("saldo", 0))),
            )
        )
    for row in payload.get("productos", []):
        db.merge(
            Product(
                id=row["id"],
                nombre=row.get("nombre", ""),
                codigo=row.get("codigo"),
                categoria=row.get("categoria"),
                precio=Decimal(str(row.get("precio", 0))),
                stock=int(row.get("stock", 0)),
                stock_minimo=int(row.get("stockMinimo", row.get("stock_minimo", 0))),
            )
        )
    for row in payload.get("proveedores", []):
        db.merge(
            Supplier(
                id=row["id"],
                nombre=row.get("nombre", ""),
                email=row.get("email"),
                telefono=row.get("telefono"),
                direccion=row.get("direccion"),
                saldo=Decimal(str(row.get("saldo", 0))),
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrar export Firestore JSON a PostgreSQL")
    parser.add_argument("--input", required=True, help="Ruta al JSON exportado")
    args = parser.parse_args()

    path = Path(args.input)
    if not path.is_file():
        raise SystemExit(f"No existe el archivo: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    _ensure_tables()

    with SessionLocal() as db:
        migrate_maestros(db, data)
        db.commit()

    print(f"Migracion completada desde {path}")


if __name__ == "__main__":
    main()
