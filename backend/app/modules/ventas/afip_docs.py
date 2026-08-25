"""Helpers de documento receptor AFIP (CUIT/DNI)."""

from __future__ import annotations


def documento_receptor(cuit: str | None = None, dni: str | None = None) -> tuple[int, int]:
    """Devuelve (DocTipo, DocNro). 80 CUIT, 96 DNI, 99 consumidor final."""

    digits_cuit = "".join(ch for ch in (cuit or "") if ch.isdigit())
    if len(digits_cuit) == 11:
        return 80, int(digits_cuit)
    digits_dni = "".join(ch for ch in (dni or "") if ch.isdigit())
    if 7 <= len(digits_dni) <= 8:
        return 96, int(digits_dni)
    return 99, 0
