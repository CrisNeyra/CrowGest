from decimal import Decimal

from app.core.db import SessionLocal
from app.core.numbering import next_int_from_numeric_strings, next_prefixed_number
from app.core.sequence_model import next_document_numero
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


def test_secuencia_no_reutiliza_por_orden_lexicografico(client) -> None:
    db = SessionLocal()
    try:
        for n in range(1, 10):
            db.add(
                Pedido(
                    id=f"lex-{n}",
                    numero=f"PED-{n:06d}",
                    cliente_id="c1",
                    estado="pending",
                    total=Decimal("0"),
                    items=[],
                )
            )
        db.commit()
        tenth = next_document_numero(db, "PED", "PED", column=Pedido.numero)
        assert tenth == "PED-000010"
        db.add(
            Pedido(
                id="lex-10",
                numero=tenth,
                cliente_id="c1",
                estado="pending",
                total=Decimal("0"),
                items=[],
            )
        )
        db.commit()
        eleventh = next_document_numero(db, "PED", "PED", column=Pedido.numero)
        assert eleventh == "PED-000011"
    finally:
        db.close()


def test_next_prefixed_number_despues_del_noveno(client) -> None:
    db = SessionLocal()
    try:
        for n in range(1, 10):
            db.add(
                Pedido(
                    id=f"str-{n}",
                    numero=f"PED-{n:06d}",
                    cliente_id="c1",
                    estado="pending",
                    total=Decimal("0"),
                    items=[],
                )
            )
        db.commit()
        assert next_prefixed_number(db, Pedido.numero, "PED") == "PED-000010"
    finally:
        db.close()


def test_next_int_from_numeric_strings_empty(client) -> None:
    db = SessionLocal()
    try:
        assert next_int_from_numeric_strings(db, Comprobante.numero_fiscal) == 1
    finally:
        db.close()
