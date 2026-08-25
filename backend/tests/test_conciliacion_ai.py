from datetime import UTC, datetime
from decimal import Decimal

from app.modules.tesoreria.conciliacion_ai import (
    BankLineSchema,
    ConciliacionRequestSchema,
    LedgerMovementSchema,
    suggest_matches,
)


def test_suggest_matches_same_amount_and_date() -> None:
    now = datetime(2026, 8, 17, tzinfo=UTC)
    payload = ConciliacionRequestSchema(
        cuenta_id="cta-1",
        bank_lines=[
            BankLineSchema(
                index=0,
                fecha=now,
                descripcion="Transferencia cliente",
                tipo="ingreso",
                monto=Decimal("1500.00"),
            )
        ],
        movimientos=[
            LedgerMovementSchema(
                id="mov-1",
                cuenta_id="cta-1",
                tipo="ingreso",
                monto=Decimal("1500.00"),
                concepto="Transferencia cliente",
                fecha=now,
            )
        ],
    )
    result = suggest_matches(payload)
    assert result.suggestions[0].selected is True
    assert result.suggestions[0].movimiento_id == "mov-1"
    assert result.suggestions[0].score >= 70


def test_suggest_matches_requires_human_when_amount_differs() -> None:
    now = datetime(2026, 8, 17, tzinfo=UTC)
    payload = ConciliacionRequestSchema(
        cuenta_id="cta-1",
        bank_lines=[
            BankLineSchema(
                index=0,
                fecha=now,
                descripcion="Pago",
                tipo="ingreso",
                monto=Decimal("100"),
            )
        ],
        movimientos=[
            LedgerMovementSchema(
                id="mov-1",
                cuenta_id="cta-1",
                tipo="ingreso",
                monto=Decimal("99"),
                fecha=now,
            )
        ],
    )
    result = suggest_matches(payload)
    assert result.suggestions[0].selected is False
    assert result.suggestions[0].movimiento_id is None
