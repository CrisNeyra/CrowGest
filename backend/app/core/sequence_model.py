"""Secuencias de numeracion inviolables (no reutilizan huecos)."""

from __future__ import annotations

from sqlalchemy import Integer, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base


class DocumentSequence(Base):
    __tablename__ = "document_sequences"

    kind: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


def next_document_numero(db: Session, kind: str, prefix: str) -> str:
    row = db.execute(
        select(DocumentSequence).where(DocumentSequence.kind == kind).with_for_update()
    ).scalar_one_or_none()
    if row is None:
        row = DocumentSequence(kind=kind, last_value=0)
        db.add(row)
        db.flush()
    row.last_value += 1
    db.flush()
    return f"{prefix}-{row.last_value:06d}"
