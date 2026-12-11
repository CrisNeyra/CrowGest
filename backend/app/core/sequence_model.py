"""Secuencias de numeracion inviolables (no reutilizan huecos)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Integer, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base


class DocumentSequence(Base):
    __tablename__ = "document_sequences"

    kind: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


def _max_suffix(db: Session, column: Any, prefix: str) -> int:
    stmt = select(column).where(column.like(f"{prefix}-%"))
    best = 0
    for value in db.scalars(stmt).all():
        if not isinstance(value, str) or "-" not in value:
            continue
        suffix = value.rsplit("-", 1)[-1]
        if suffix.isdigit():
            best = max(best, int(suffix))
    return best


def next_document_numero(
    db: Session,
    kind: str,
    prefix: str,
    *,
    column: Any | None = None,
) -> str:
    stmt = select(DocumentSequence).where(DocumentSequence.kind == kind)
    if db.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    row = db.scalar(stmt)
    if row is None:
        start = _max_suffix(db, column, prefix) if column is not None else 0
        row = DocumentSequence(kind=kind, last_value=start)
        db.add(row)
        db.flush()
    row.last_value += 1
    db.flush()
    return f"{prefix}-{row.last_value:06d}"
