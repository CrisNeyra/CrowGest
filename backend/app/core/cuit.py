"""Validacion de CUIT argentino (AFIP)."""

from __future__ import annotations

_MULTIPLIERS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def digits_only(value: str | None) -> str:
    if not value:
        return ""
    return "".join(ch for ch in value if ch.isdigit())


def is_valid_cuit(value: str | None) -> bool:
    digits = digits_only(value)
    if len(digits) != 11:
        return False
    total = sum(int(d) * m for d, m in zip(digits[:10], _MULTIPLIERS, strict=True))
    resto = total % 11
    verificador = 11 - resto
    if verificador == 11:
        verificador = 0
    elif verificador == 10:
        return False
    return verificador == int(digits[10])


def normalize_cuit(value: str | None) -> str | None:
    digits = digits_only(value)
    if not digits:
        return None
    return digits
