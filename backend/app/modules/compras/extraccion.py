"""Extraccion heuristica de comprobantes de proveedor (sin LLM en CI)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, Field


class ComprobanteExtractRequest(BaseModel):
    texto: str = Field(min_length=8, max_length=20000)


class ComprobanteExtractedSchema(BaseModel):
    proveedor_nombre: str | None = None
    cuit: str | None = None
    numero: str | None = None
    total: Decimal | None = None
    confidence: float = 0
    engine: str = "regex-v1"


_CUIT_RE = re.compile(r"\b(\d{2}-?\d{8}-?\d)\b")
_NUMERO_RE = re.compile(
    r"\b(?:FA|FB|FC|NC|ND|A|B|C)[-\s]?(\d{4,5})[-\s]?(\d{6,8})\b",
    re.IGNORECASE,
)
_TOTAL_RE = re.compile(
    r"(?:total|importe total)\s*:?\s*\$?\s*([\d.]+,\d{2}|\d+)",
    re.IGNORECASE,
)
_RAZON_RE = re.compile(r"(?:razon social|proveedor|emisor)\s*:?\s*(.+)", re.IGNORECASE)


def _parse_money(raw: str) -> Decimal | None:
    normalized = raw.strip().replace(".", "").replace(",", ".")
    try:
        value = Decimal(normalized)
    except InvalidOperation:
        return None
    if value <= 0:
        return None
    return value.quantize(Decimal("0.01"))


def extract_comprobante_from_text(texto: str) -> ComprobanteExtractedSchema:
    confidence = 0.0
    cuit = None
    cuit_match = _CUIT_RE.search(texto)
    if cuit_match:
        digits = re.sub(r"\D", "", cuit_match.group(1))
        cuit = f"{digits[:2]}-{digits[2:10]}-{digits[10:]}"
        confidence += 0.3

    numero = None
    numero_match = _NUMERO_RE.search(texto)
    if numero_match:
        numero = f"{numero_match.group(1).zfill(5)}-{numero_match.group(2).zfill(8)}"
        confidence += 0.3

    total = None
    total_match = _TOTAL_RE.search(texto)
    if total_match:
        total = _parse_money(total_match.group(1))
        if total is not None:
            confidence += 0.3

    proveedor_nombre = None
    razon_match = _RAZON_RE.search(texto)
    if razon_match:
        proveedor_nombre = razon_match.group(1).strip().split("\n")[0][:255]
        confidence += 0.1

    return ComprobanteExtractedSchema(
        proveedor_nombre=proveedor_nombre,
        cuit=cuit,
        numero=numero,
        total=total,
        confidence=min(confidence, 1.0),
    )
