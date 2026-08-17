from decimal import Decimal

from app.core.db import SessionLocal
from app.core.numbering import next_int_from_numeric_strings, next_prefixed_number
from app.modules.ventas.models import Comprobante
from app.modules.ventas.operaciones_models import Pedido


def test_next_prefixed_number_increments(client) -> None:
    db = SessionLocal()
    try:
        first = next_prefixed_number(db, Pedido.numero, "PED")
        assert first == "PED-000001"
        db.add(
            Pedido(
                id="p1",
                numero=first,
                cliente_id="c1",
                estado="pending",
                total=Decimal("0"),
                items=[],
            )
        )
        db.commit()
        second = next_prefixed_number(db, Pedido.numero, "PED")
        assert second == "PED-000002"
    finally:
        db.close()


def test_next_int_from_numeric_strings_empty(client) -> None:
    db = SessionLocal()
    try:
        assert next_int_from_numeric_strings(db, Comprobante.numero_fiscal) == 1
    finally:
        db.close()
