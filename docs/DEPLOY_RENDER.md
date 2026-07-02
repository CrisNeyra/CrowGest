# Deploy del backend en Render

Guía para desplegar **CrowGest API** en [Render](https://render.com) con Postgres gestionado.

## Prerrequisitos

- Cuenta en Render
- Proyecto Firebase con service account (para validar JWT en producción)
- Frontend en Vercel (`crowgest.vercel.app`)

## Opción A: Blueprint (`render.yaml`)

1. En Render Dashboard → **New** → **Blueprint**
2. Conectar el repo `CrisNeyra/CrowGest`
3. Render detecta [`render.yaml`](../render.yaml) y crea:
   - Web Service `crowgest-api` (Docker, target `prod`)
   - Postgres `crowgest-db`

## Opción B: Manual

### 1. Base de datos

- **New** → **PostgreSQL** → nombre `crowgest-db`, plan Free
- Copiar **Internal Database URL** (o External si probás desde fuera)

### 2. Web Service

- **New** → **Web Service** → conectar repo
- **Root Directory:** `backend`
- **Runtime:** Docker
- **Dockerfile Path:** `Dockerfile` (target `prod` vía `docker build --target prod`)
- **Health Check Path:** `/api/v1/health`
- **Start Command:** `./scripts/render_start.sh`

### 3. Variables de entorno

| Variable | Valor |
|----------|-------|
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `AUTH_DISABLED` | `false` |
| `DATABASE_URL` | URL de Postgres (Render inyecta `postgresql://`; el backend normaliza a `postgresql+psycopg://`) |
| `CORS_ORIGINS` | `["https://crowgest.vercel.app","http://localhost:5173"]` |
| `FIREBASE_PROJECT_ID` | ID del proyecto Firebase |
| `FIREBASE_CREDENTIALS_JSON` | JSON del service account (pegar inline o path) |
| `AFIP_MODE` | `simulated` (hasta tener certificados) |

## Migraciones

El script [`backend/scripts/render_start.sh`](../backend/scripts/render_start.sh) ejecuta `alembic upgrade head` antes de arrancar uvicorn.

Para migrar manualmente desde Render Shell:

```bash
alembic upgrade head
```

## Smoke test post-deploy

```bash
curl https://<tu-servicio>.onrender.com/api/v1/health
# {"status":"ok","version":"0.1.0","environment":"production"}
```

Con JWT válido:

```bash
curl -H "Authorization: Bearer <token>" \
  https://<tu-servicio>.onrender.com/api/v1/maestros/clientes
```

## Vercel (solo cuando esté estable)

En **Preview** (no Production todavía):

| Variable | Valor |
|----------|-------|
| `VITE_DATA_SOURCE` | `api` |
| `VITE_API_URL` | `https://<tu-servicio>.onrender.com` |

Production sigue con `VITE_DATA_SOURCE=firestore` hasta validar el flujo completo en Preview.

## Troubleshooting

| Problema | Solución |
|----------|----------|
| 502 al arrancar | Revisar logs: migración fallida o `DATABASE_URL` incorrecta |
| CORS bloqueado | Verificar `CORS_ORIGINS` incluye el dominio Vercel exacto |
| 401 en API | `AUTH_DISABLED=false` requiere JWT Firebase; frontend debe enviar Bearer |
| Cold start lento (plan free) | Normal en Render free; considerar plan paid para staging estable |
