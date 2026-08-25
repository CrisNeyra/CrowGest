"""Numeracion correlativa con lock en PostgreSQL."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def next_prefixed_number(db: Session, column: Any, prefix: str) -> str:
    """Devuelve PREFIX-00000N tomando el maximo existente (no count, evita huecos/duplicados)."""

    stmt = (
        select(column).where(column.like(f"{prefix}-%")).order_by(column.desc()).limit(1)
    )
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    last = db.scalar(stmt)
    n = 0
    if isinstance(last, str) and "-" in last:
        suffix = last.rsplit("-", 1)[-1]
        if suffix.isdigit():
            n = int(suffix)
    return f"{prefix}-{n + 1:06d}"


def next_int_from_numeric_strings(db: Session, column: Any) -> int:
    """Siguiente entero a partir de columnas string numerico (numero fiscal)."""

    stmt = select(func.max(column)).where(column.is_not(None))
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    raw = db.scalar(stmt)
    if raw is None:
        return 1
    try:
        return int(str(raw).lstrip("0") or "0") + 1
    except ValueError:
        return 1
