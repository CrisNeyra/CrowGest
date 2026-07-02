/**
 * Genera tipos TypeScript desde el OpenAPI del backend.
 * Uso: npm run api:types (backend en http://localhost:8000)
 */
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const API_URL = (process.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
const OUT = join(dirname(fileURLToPath(import.meta.url)), '../src/api/generated/api-types.ts');

async function main() {
  const res = await fetch(`${API_URL}/api/v1/openapi.json`);
  if (!res.ok) {
    console.error(`No se pudo obtener OpenAPI desde ${API_URL}: ${res.status}`);
    process.exit(1);
  }
  const spec = await res.json();
  const { default: openapiTS } = await import('openapi-typescript');
  const types = await openapiTS(spec);
  mkdirSync(dirname(OUT), { recursive: true });
  writeFileSync(OUT, types, 'utf8');
  console.log(`Tipos generados en ${OUT}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
