# Arquitectura CrowGest

## Visión

CrowGest migra hacia **PostgreSQL + FastAPI** como fuente única de verdad operativa. **Firebase Auth** permanece para identidad (JWT). Firestore se retira progresivamente del frontend.

```mermaid
flowchart LR
  FE[React + TanStack Query]
  FB[Firebase Auth]
  API[FastAPI]
  PG[(PostgreSQL)]
  AFIP[WS AFIP/ARCA]
  FE --> FB
  FE -->|REST JWT| API
  API --> PG
  API --> AFIP
```

## ADR-001: PostgreSQL como fuente de verdad

**Estado:** Aceptado — en migración

Toda entidad de negocio (clientes, pedidos, stock, tesorería) persiste en PostgreSQL vía SQLAlchemy 2. Dinero con `Numeric(18,4)` y `Decimal` en Python.

## ADR-002: Firebase solo para Auth

**Estado:** Aceptado

El frontend obtiene JWT de Firebase Auth. El backend valida el token con `firebase-admin` en `get_current_user`. No se escriben datos operativos en Firestore en modo `VITE_DATA_SOURCE=api`.

## ADR-003: AFIP vía backend exclusivamente

**Estado:** Aceptado

La emisión de CAE (WSAA + WSFEv1) ocurre solo en el backend (`afip_service.py`, `afip_wsfe.py`). Modos: `simulated`, `homologacion`, `production`. Reintentos y caché de token WSAA en `resilience.py` y `wsaa_token_cache.py`.

## Feature flag de migración

| Variable | Valores | Efecto |
|----------|---------|--------|
| `VITE_DATA_SOURCE` | `firestore` (default) | Frontend usa Firestore para datos |
| `VITE_DATA_SOURCE` | `api` | Frontend usa REST; colecciones migradas dejan `onSnapshot` |
| `VITE_API_URL` | URL del backend | Requerida para API y comprobantes fiscales |

Colecciones migradas a API (modo `VITE_DATA_SOURCE=api`):

| Recurso | Estado frontend | Notas |
|---------|-----------------|-------|
| clientes | Migrado | CRUD vía `maestrosApi.js` + `DataContext` |
| productos | Migrado | Mapeo `stockMinimo` ↔ `stock_minimo` |
| proveedores | Migrado | Mapeo `saldoPendiente` ↔ `saldo` |
| movimientos / kardex | Migrado | `inventario` API + `ajustarStockManual` |
| presupuestos, pedidos, remitos | Migrado | `ventasApi.js` + adapter `DataContext` |
| vendedores, condiciones, bonificaciones | Pendiente | Siguen en Firestore |

## Módulos backend

| Módulo | Prefijo API | Estado |
|--------|-------------|--------|
| maestros | `/api/v1/maestros` | Clientes, productos, proveedores |
| inventario | `/api/v1/inventario` | Kardex, ajustes de stock |
| ventas | `/api/v1/ventas` | Presupuestos, pedidos, remitos, comprobantes fiscales |
| compras | `/api/v1/compras` | OC, remitos compra, comprobantes proveedor |
| tesoreria | `/api/v1/tesoreria` | Cuentas, movimientos, pagos |
| ctacte | `/api/v1/ctacte` | Saldos clientes/proveedores |
| reportes | `/api/v1/reportes` | Resúmenes y comisiones |

## Migración Firestore → PostgreSQL

```bash
# 1. Exportar colecciones desde Firebase (script propio o consola)
# 2. Importar
cd backend
uv run python scripts/migrate_firestore_to_pg.py --input export.json
```

## Deploy

| Entorno | Frontend | Backend | Datos |
|---------|----------|---------|-------|
| Local | `npm run dev` | `docker compose up` | Postgres local |
| Staging | Vercel Preview (`VITE_DATA_SOURCE=api`) | Render ([DEPLOY_RENDER.md](./DEPLOY_RENDER.md)) | Postgres Render |
| Producción | Vercel (`VITE_DATA_SOURCE=firestore` hasta cutover) | Render | Postgres Render |

## CI

- Frontend: ESLint, Vitest, build
- Backend: Ruff, mypy, pytest
- Firestore rules: emulador (transición)
