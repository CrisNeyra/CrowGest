"""Plan de cuentas pyme argentino (seed idempotente)."""

from __future__ import annotations

PLAN_PYME: tuple[tuple[str, str, str, bool], ...] = (
    ("1", "ACTIVO", "activo", False),
    ("1.1", "Activo corriente", "activo", False),
    ("1.1.01", "Caja", "activo", True),
    ("1.1.02", "Bancos", "activo", True),
    ("1.1.10", "Deudores por ventas", "activo", True),
    ("1.1.20", "IVA credito fiscal", "activo", True),
    ("2", "PASIVO", "pasivo", False),
    ("2.1", "Pasivo corriente", "pasivo", False),
    ("2.1.10", "Proveedores", "pasivo", True),
    ("2.1.20", "IVA debito fiscal", "pasivo", True),
    ("3", "PATRIMONIO NETO", "pn", False),
    ("3.1.01", "Capital", "pn", True),
    ("3.1.90", "Resultado del ejercicio", "pn", True),
    ("4", "RESULTADO POSITIVO", "resultado_positivo", False),
    ("4.1.01", "Ventas", "resultado_positivo", True),
    ("4.1.10", "Ingresos varios", "resultado_positivo", True),
    ("5", "RESULTADO NEGATIVO", "resultado_negativo", False),
    ("5.1.01", "Compras / CMV", "resultado_negativo", True),
    ("5.1.10", "Gastos varios", "resultado_negativo", True),
)

CODIGO_CAJA = "1.1.01"
CODIGO_BANCOS = "1.1.02"
CODIGO_DEUDORES = "1.1.10"
CODIGO_IVA_CREDITO = "1.1.20"
CODIGO_PROVEEDORES = "2.1.10"
CODIGO_IVA_DEBITO = "2.1.20"
CODIGO_VENTAS = "4.1.01"
CODIGO_INGRESOS = "4.1.10"
CODIGO_COMPRAS = "5.1.01"
CODIGO_GASTOS = "5.1.10"
