"""Utilitarios transversales (email SMTP preparado)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EnviarEmailSchema(BaseModel):
    to: str = Field(min_length=3, max_length=255)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=8000)


class SmtpStatusSchema(BaseModel):
    configured: bool
    detail: str
