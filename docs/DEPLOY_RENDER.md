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
| `ENVIRONMENT` | `staging` (API con CAE simulado). Usá `production` solo con `AFIP_MODE=homologacion` o `production` y certificados |
| `DEBUG` | `false` |
| `AUTH_DISABLED` | `false` |
| `DATABASE_URL` | URL de Postgres (Render inyecta `postgresql://`; el backend normaliza a `postgresql+psycopg://`) |
| `CORS_ORIGINS` | `["https://crowgest.vercel.app","http://localhost:5173"]` |
| `FIREBASE_PROJECT_ID` | ID del proyecto Firebase |
| `FIREBASE_CREDENTIALS_JSON` | JSON del service account (pegar inline o path) |
| `AFIP_MODE` | `simulated` en staging. En production fiscal: `homologacion` o `production` |

## Migraciones

El script [`backend/scripts/render_start.sh`](../backend/scripts/render_start.sh) ejecuta `alembic upgrade head` antes de arrancar uvicorn.

Head unico: `20261210_015`. Si una base local aplico la revision ramificada `20260824_008` (eliminada), hacer:

```bash
alembic stamp 20260819_012
alembic upgrade head
```

(solo si esas columnas ya existen; si no, `upgrade head` alcanza).

Para migrar manualmente desde Render Shell:

```bash
alembic upgrade head
```

## Smoke test post-deploy

```bash
curl https://<tu-servicio>.onrender.com/api/v1/health
# {"status":"ok","version":"0.1.0","environment":"staging"}
```

Con JWT válido:

```bash
curl -H "Authorization: Bearer <token>" \
  https://<tu-servicio>.onrender.com/api/v1/maestros/clientes
```

## Vercel (frontend productivo)

En **Production** y Preview:

| Variable | Valor |
|----------|-------|
| `VITE_DATA_SOURCE` | `api` |
| `VITE_API_URL` | `https://<tu-servicio>.onrender.com` |

No uses Firestore como origen operativo. En producción el frontend fuerza `api` salvo `VITE_ALLOW_FIRESTORE_LEGACY=true`. Sin `VITE_API_URL` el build no habla con el backend.

El blueprint de Render queda en `ENVIRONMENT=staging` y `AFIP_MODE=simulated` (plan free). Eso no es operación fiscal: `production` rechaza el modo simulado.

## Troubleshooting

| Problema | Solución |
|----------|----------|
| 502 al arrancar | Revisar logs: migración fallida o `DATABASE_URL` incorrecta |
| CORS bloqueado | Verificar `CORS_ORIGINS` incluye el dominio Vercel exacto |
| 401 en API | `AUTH_DISABLED=false` requiere JWT Firebase; frontend debe enviar Bearer |
| Cold start lento (plan free) | Normal en Render free; considerar plan paid para staging estable |
