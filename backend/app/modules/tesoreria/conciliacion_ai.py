"""Sugerencias de conciliacion bancaria (copiloto heuristic + schema estable).

No llama a un LLM en CI: puntua matches monto/tipo/fecha/texto.
Un humano confirma antes de conciliar (humano-en-el-loop).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class BankLineSchema(BaseModel):
    index: int
    fecha: datetime
    descripcion: str = ""
    referencia: str = ""
    tipo: Literal["ingreso", "egreso"]
    monto: Decimal = Field(gt=0)


class LedgerMovementSchema(BaseModel):
    id: str
    cuenta_id: str
    tipo: Literal["ingreso", "egreso"]
    monto: Decimal = Field(gt=0)
    concepto: str | None = None
    fecha: datetime
    conciliado: bool = False
    anulado: bool = False


class ConciliacionSuggestionSchema(BaseModel):
    bank_index: int
    movimiento_id: str | None = None
    score: int = 0
    selected: bool = False
    reason: str = ""


class ConciliacionRequestSchema(BaseModel):
    cuenta_id: str
    bank_lines: list[BankLineSchema]
    movimientos: list[LedgerMovementSchema]


class ConciliacionResponseSchema(BaseModel):
    suggestions: list[ConciliacionSuggestionSchema]
    engine: str = "heuristic-v1"


def suggest_matches(payload: ConciliacionRequestSchema) -> ConciliacionResponseSchema:
    used: set[str] = set()
    suggestions: list[ConciliacionSuggestionSchema] = []

    for line in payload.bank_lines:
        best_id: str | None = None
        best_score = 0
        best_reason = "sin match"

        for mov in payload.movimientos:
            if mov.cuenta_id != payload.cuenta_id or mov.conciliado or mov.anulado:
                continue
            if mov.id in used:
                continue
            if abs(mov.monto - line.monto) > Decimal("0.01"):
                continue
            if mov.tipo != line.tipo:
                continue

            days = abs((mov.fecha.date() - line.fecha.date()).days)
            score = 60
            reason_parts = ["monto y tipo"]
            if days == 0:
                score += 25
                reason_parts.append("misma fecha")
            elif days <= 3:
                score += 15
                reason_parts.append("fecha cercana")

            text = f"{mov.concepto or ''} {line.descripcion} {line.referencia}".lower()
            for word in (mov.concepto or "").lower().split():
                if len(word) > 4 and word in text:
                    score += 10
                    reason_parts.append("texto")
                    break

            if score > best_score:
                best_score = score
                best_id = mov.id
                best_reason = ", ".join(reason_parts)

        selected = best_score >= 70 and best_id is not None
        if selected and best_id:
            used.add(best_id)
        suggestions.append(
            ConciliacionSuggestionSchema(
                bank_index=line.index,
                movimiento_id=best_id if selected else None,
                score=best_score if selected else 0,
                selected=selected,
                reason=best_reason if selected else "requiere revision humana",
            )
        )

    return ConciliacionResponseSchema(suggestions=suggestions)
