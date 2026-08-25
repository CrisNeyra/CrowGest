"""Listado de auditoria (tabla audit_logs)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.db import get_db
from app.core.permissions import require_permission
from app.modules.ventas.models import AuditLog

router = APIRouter(prefix="/auditoria", tags=["auditoria"])


class AuditReadSchema(BaseModel):
    id: str
    action: str
    entity: str
    entity_id: str
    entity_label: str | None = None
    amount: Any = None
    user_id: str
    user_email: str | None = None
    payload: dict[str, Any] | None = None
    created_at: datetime


@router.get("", response_model=list[AuditReadSchema])
def listar_auditoria(
    db: Session = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("users:manage")),
) -> list[AuditReadSchema]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(500)).all()
    result: list[AuditReadSchema] = []
    for row in rows:
        payload = row.payload or {}
        result.append(
            AuditReadSchema(
                id=str(row.id),
                action=row.action,
                entity=row.entity_type,
                entity_id=row.entity_id,
                entity_label=str(payload.get("entityLabel") or payload.get("numero") or ""),
                amount=payload.get("amount") or payload.get("total"),
                user_id=row.user_id,
                user_email=str(payload.get("userEmail") or row.user_id),
                payload=payload,
                created_at=row.created_at,
            )
        )
    return result
