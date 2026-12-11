# Gest Crow — Sistema de Gestión ERP/CRM

[![CI](https://github.com/CrisNeyra/CrowGest/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/CrisNeyra/CrowGest/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/demo-crowgest.vercel.app-0ea5e9)](https://crowgest.vercel.app)
![React](https://img.shields.io/badge/React-18-61dafb?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169e1?logo=postgresql&logoColor=white)

**Gest Crow** es un ERP/CRM web para pymes argentinas: ventas, compras, stock, tesorería, cuentas corrientes, comisiones y facturación fiscal (AFIP/ARCA). Interfaz inspirada en sistemas de gestión corporativos, con navegación por módulos y tablas operativas densas.

**Producción:** [crowgest.vercel.app](https://crowgest.vercel.app)

## Arquitectura

El proyecto migra hacia **PostgreSQL + FastAPI** como fuente única de verdad. **Firebase** queda exclusivamente para autenticación (JWT). Durante la transición, el frontend puede operar con Firestore (`VITE_DATA_SOURCE=firestore`) o con la API (`VITE_DATA_SOURCE=api`).

```mermaid
flowchart LR
  subgraph target [Arquitectura objetivo]
    FE[React + TanStack Query]
    FB[Firebase Auth]
    API[FastAPI]
    PG[(PostgreSQL)]
    AFIP[WS AFIP/ARCA]
    FE --> FB
    FE -->|HTTP REST JWT| API
    API --> PG
    API --> AFIP
  end
```

### Estado de migración

| Módulo | Fuente actual | Estado |
|--------|---------------|--------|
| Auth | Firebase Auth | Estable |
| Maestros — clientes | API PostgreSQL | Migrado (`VITE_DATA_SOURCE=api`) |
| Maestros — productos | API PostgreSQL | Migrado (`VITE_DATA_SOURCE=api`) |
| Maestros — proveedores | API PostgreSQL | Migrado (`VITE_DATA_SOURCE=api`) |
| Maestros — vendedores, condiciones, bonificaciones | API PostgreSQL | Migrado (`API_MANAGED_COLLECTIONS`) |
| Stock kardex / movimientos | API PostgreSQL | Migrado (`inventario` + `inventarioApi.js`) |
| Ventas (presupuestos, pedidos, remitos, vínculos) | API PostgreSQL | Migrado. Anular y vincular remito van por la API |
| Comprobantes fiscales / AFIP | FastAPI + PostgreSQL | Implementado (CAE simulado fuera de production) |
| Compras | API PostgreSQL | Migrado, incluida anulación de remito de compra |
| Tesorería / Cta. Cte. | API PostgreSQL | Migrado |
| Comisiones / Reportes | API PostgreSQL | Agregados dentro de `reportes`, sin módulo `comisiones/` |

## Logros técnicos

- **Patrón Repository/Service** en backend con `Decimal` y `Numeric(18,4)` — sin `float` para dinero.
- **Emisión fiscal AFIP** con modos `simulated`, `homologacion` y `production`; reintentos y caché de token WSAA.
- **Reglas de dominio** aplicadas en backend: pedido `authorized` antes de facturar, CAE inmutable (NC para anular), stock al remito, desvinculación revierte stock.
- **Permisos por rol** (`PermissionsContext`) con matriz de capacidades y validación en UI.
- **CI** con Vitest (frontend), emulador Firestore rules, ruff + mypy + pytest (backend).
- **Modo claro/oscuro** con tokens semánticos Tailwind y `ThemeContext`.

## Módulos

| Módulo | Funcionalidad |
|--------|-----------------|
| **Inicio** | Dashboard con KPIs, gráficos y alertas operativas |
| **Ventas** | Clientes, presupuestos, pedidos, a facturar, remitos, cuenta corriente, mostrador |
| **Compras** | Proveedores, órdenes de compra, remitos de compra, comprobantes, cta. proveedores |
| **Almacén** | Productos, stock y kardex |
| **Tesorería** | Caja/bancos, pagos, movimientos |
| **Equipo** | Vendedores (maestros), comisiones |
| **Informes** | Reportes exportables (PDF/Excel), auditoría |
| **Administración** | Configuración, usuarios y permisos |

## Stack

| Capa | Tecnologías |
|------|-------------|
| Frontend | React 18, Vite, Tailwind CSS, React Router, TanStack Query, Framer Motion, Recharts, Sonner |
| Auth | Firebase Auth (JWT validado en backend) |
| Datos | PostgreSQL (objetivo) — Firestore en transición |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| Exportación | jsPDF, jsPDF-AutoTable, XLSX |
| Calidad | ESLint, Prettier, Vitest, Ruff, mypy, pytest, GitHub Actions |

## Instalación local

```bash
git clone https://github.com/CrisNeyra/CrowGest.git
cd CrowGest
npm install
```

Creá un `.env` en la raíz (ver [`.env.example`](.env.example)):

```env
VITE_FIREBASE_API_KEY=tu_api_key
VITE_FIREBASE_AUTH_DOMAIN=tu_auth_domain
VITE_FIREBASE_PROJECT_ID=tu_project_id
VITE_FIREBASE_STORAGE_BUCKET=tu_storage_bucket
VITE_FIREBASE_MESSAGING_SENDER_ID=tu_messaging_sender_id
VITE_FIREBASE_APP_ID=tu_app_id
VITE_API_URL=http://localhost:8000
VITE_DATA_SOURCE=firestore
```

Arrancá el frontend:

```bash
npm run dev
```

La app queda en `http://localhost:3000`.

### Backend + PostgreSQL

```bash
docker compose up --build
```

O manualmente:

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Ver [backend/README.md](backend/README.md) y [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Para publicar cambios en GitHub, ver [docs/GITHUB_PUBLISH.md](docs/GITHUB_PUBLISH.md).

### Migración Firestore → PostgreSQL (demo local)

```bash
cd backend
uv run python scripts/migrate_firestore_to_pg.py --input export.json
```

## Scripts útiles

```bash
npm run lint          # ESLint
npm run test          # Vitest
npm run build         # Build de producción
npm run test:rules    # Reglas Firestore (JDK 21 + emulador)

cd backend && uv run ruff check . && uv run mypy app && uv run pytest -q
```

## Acceso demo (solo desarrollo)

El modo demo está **deshabilitado en producción**. Solo se activa con `npm run dev` o `VITE_ENABLE_DEMO_ACCESS=true` en `.env` local — **nunca** en Vercel.

Para mostrar la UI a reclutadores sin credenciales públicas, usá capturas en [`docs/images/`](docs/images/).

## Despliegue

- **Frontend:** Vercel — variables `VITE_FIREBASE_*`; cada push a `master` despliega automáticamente.
- **Backend:** Docker Compose en desarrollo; producción requiere deploy en Render/Fly/Railway con `VITE_API_URL` apuntando a la API.

URL actual: **https://crowgest.vercel.app**

## Estructura del proyecto

```
├── src/                 # Frontend React
│   ├── api/             # Cliente HTTP y hooks TanStack Query
│   ├── components/      # UI, layout
│   ├── context/         # Auth, permisos, datos (en migración)
│   └── pages/           # Módulos funcionales
├── backend/             # API FastAPI + Alembic
├── docs/                # Arquitectura, capturas
├── firestore.rules      # Reglas Firestore (transición)
└── docker-compose.yml   # Postgres + backend
```

## Licencia y uso

Proyecto privado de gestión empresarial. Desarrollado para optimizar la operación de pequeñas y medianas empresas en Argentina.
