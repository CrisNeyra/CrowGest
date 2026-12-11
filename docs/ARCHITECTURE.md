# Arquitectura CrowGest

## Visión

**PostgreSQL + FastAPI** es la fuente única de verdad operativa. **Firebase Auth** cubre identidad (JWT y custom claims). Firestore no es origen de datos de negocio.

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

**Estado:** Aceptado — cutover

Toda entidad de negocio (clientes, pedidos, stock, tesorería, comprobantes) persiste en PostgreSQL vía SQLAlchemy 2. Dinero con `Numeric(18,4)` y `Decimal` en Python.

## ADR-002: Firebase solo para Auth (y directorio de usuarios)

**Estado:** Aceptado

El frontend obtiene JWT de Firebase Auth. El backend valida el token con `firebase-admin` en `get_current_user`. Los roles de API salen de custom claims (`role` / `rol`).

La colección Firestore `usuarios` es un **directorio de perfiles** para la pantalla Configuración, no el maestro operativo. Al cambiar un rol, `PATCH /api/v1/usuarios/{uid}/rol` sincroniza claims.

## ADR-003: AFIP vía backend exclusivamente

**Estado:** Aceptado

La emisión de CAE (WSAA + WSFEv1) ocurre solo en el backend. Modos: `simulated` (staging/dev), `homologacion`, `production`. En `ENVIRONMENT=production` está prohibido `AFIP_MODE=simulated`.

## Feature flag de datos

| Variable | Valores | Efecto |
|----------|---------|--------|
| `VITE_DATA_SOURCE` | `api` (default) | REST → PostgreSQL |
| `VITE_DATA_SOURCE` | `firestore` | Legado local; **ignorado en build de producción** salvo `VITE_ALLOW_FIRESTORE_LEGACY=true` |
| `VITE_API_URL` | URL del backend | Obligatoria en producción |
| `VITE_ALLOW_FIRESTORE_LEGACY` | `true` | Emergencia: reactivar Firestore en prod |

Colecciones de negocio van por API (`API_MANAGED_COLLECTIONS` en `src/context/data/collections.js`).

## Módulos backend

| Módulo | Prefijo API | Estado |
|--------|-------------|--------|
| maestros | `/api/v1/maestros` | Clientes, productos, proveedores, comerciales |
| inventario | `/api/v1/inventario` | Kardex, ajustes de stock |
| ventas | `/api/v1/ventas` | Presupuestos, pedidos, remitos, comprobantes fiscales |
| compras | `/api/v1/compras` | OC, remitos compra, comprobantes proveedor |
| tesoreria | `/api/v1/tesoreria` | Cuentas, movimientos, pagos |
| ctacte | `/api/v1/ctacte` | Saldos clientes/proveedores |
| reportes | `/api/v1/reportes` | Resúmenes y comisiones |
| usuarios | `/api/v1/usuarios` | Asignación de rol + claims |
| contabilidad | `/api/v1/contabilidad` | Plan de cuentas y asientos |

## Migración Firestore → PostgreSQL

```bash
cd backend
uv run python scripts/migrate_firestore_to_pg.py --input export.json
```

## Deploy

| Entorno | Frontend | Backend | Datos |
|---------|----------|---------|-------|
| Local | `npm run dev` (`VITE_DATA_SOURCE=api`) | `docker compose up` | Postgres local |
| Staging | Vercel (`VITE_DATA_SOURCE=api`) | Render `ENVIRONMENT=staging`, `AFIP_MODE=simulated` | Postgres Render |
| Producción fiscal | Vercel + `VITE_API_URL` | Render `ENVIRONMENT=production` + certs AFIP | Postgres Render |

Head Alembic vigente: `20261210_015`.

## Fases siguientes (prioridad media/baja)

1. **Hecho (media-1):** tests NC/desvincular/pago/anular, filtros de reportes, tope de listados, SMTP solo mailto.
2. **Hecho (media-2):** hooks Query para maestros comerciales, compras y tesorería.
3. **Hecho (media-3):** E2E UI autenticado pedido → remito → factura → CAE (`e2e/ui-flujo-venta.spec.ts`).
4. **Baja:** comisiones reales, export API, páginas `.tsx`, repositorios faltantes.
5. **Después:** cutover Vercel (`VITE_API_URL`).

- Frontend: ESLint, Vitest, build
- Backend: Ruff, mypy, pytest, **un solo head Alembic**
- Auditoría: `npm audit` y `pip-audit` **bloquean** en severidad high+
- Firestore rules: emulador (directorio `usuarios` y legado)
