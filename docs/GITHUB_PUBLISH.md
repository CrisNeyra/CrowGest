# Guía para publicar en GitHub

Pasos para subir los cambios de migración maestros cuando estés listo.

## 1. Verificar cambios locales

```bash
cd C:\Users\crow\.vscode\Crowgestion
git status
git diff --stat
```

## 2. Revisar secretos

No commitear:

- `.env` (solo `.env.example`)
- Credenciales Firebase / certificados AFIP
- `firebase-adminsdk*.json`

## 3. Crear rama (recomendado)

```bash
git checkout -b feat/maestros-api-productos-proveedores
```

## 4. Agregar archivos

```bash
git add README.md docs/ src/ backend/ .github/ .env.example package.json package-lock.json
git status
```

## 5. Commit

En PowerShell:

```powershell
git commit -m "feat(maestros): migrar productos y proveedores a API PostgreSQL"
```

## 6. Push

```bash
git push -u origin feat/maestros-api-productos-proveedores
```

O directo a `master`:

```bash
git push origin master
```

## 7. Pull Request

En GitHub: **Compare & pull request**

- Título: `feat(maestros): productos y proveedores vía API`
- Checklist: tests CI, `VITE_DATA_SOURCE=api` solo para dev local
- Esperar jobs: frontend, backend, firestore-rules, repo-hygiene

## 8. Producción Vercel

Mantener en producción:

- `VITE_DATA_SOURCE=firestore` (o sin definir)
- `VITE_FIREBASE_*` configuradas

Activar `VITE_DATA_SOURCE=api` solo cuando el backend esté desplegado y `VITE_API_URL` apunte a él.
