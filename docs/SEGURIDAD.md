# Seguridad de CrowGest

Ningún sistema queda sin riesgos. Este documento lista lo ya cerrado en código, las fases y las herramientas de auditoría.

## Hecho en código (fases 1-4)

- `AUTH_DISABLED` solo con `ENVIRONMENT=test`.
- GET de ventas/compras/inventario con `require_permission`.
- Swagger/OpenAPI apagado en staging y production.
- Demo desactivado si `import.meta.env.PROD`.
- Firebase credentials obligatorias en staging/production; `AFIP_MODE=simulated` prohibido en production.
- CORS sin `*`; methods/headers acotados.
- Import bancario limitado a 500 filas.
- JWT con `check_revoked=True`.
- Mutaciones de maestros en UI/DataContext con `maestros:write`.
- Headers en `vercel.json` (CSP, HSTS, frame deny).
- Firestore: tesorería/auditoría no las lee un vendedor; vendedor solo crea (no update/delete) en clientes/ventas/pedidos.
- Script de custom claims: `backend/scripts/sync_firebase_claims.py` (fallback).
- Cambio de rol en Configuración llama `PATCH /api/v1/usuarios/{uid}/rol`.
- CI: job `security-scan`: `npm run audit:prod` bloquea high/critical en **dependencias directas** (allowlist: `xlsx`, `firebase` sin parche usable); `pip-audit` bloquea; gitleaks.

## Herramientas

1. **OWASP ZAP** o **Burp Suite** — proxy autenticado; rol `vendedor` no debe leer tesorería ni asientos.
2. **Gitleaks** / secret scanning.
3. **`npm audit`**, **`pip-audit`**, **OSV-Scanner**.
4. **Bandit** / ruff.
5. **`npm run test:rules`**.
6. **GitHub CodeQL**.
7. Skill **Security Review** en Cursor sobre el diff.

## Qué no hacer en producción

- No subir `.env` con `VITE_DEMO_PASSWORD`.
- No usar `AUTH_DISABLED=true`.
- No dejar `VITE_DATA_SOURCE=firestore` en Vercel Production.
- Tras cambiar un rol, confirmar `claims_synced: true`; el usuario debe refrescar sesión.
