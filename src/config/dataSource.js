/** Fuente de datos operativa del frontend.

 * Default: API (PostgreSQL). Firestore queda como legado de transicion.
 * En build de produccion se fuerza `api` salvo `VITE_ALLOW_FIRESTORE_LEGACY=true`.
 */
const RAW_SOURCE = (import.meta.env.VITE_DATA_SOURCE || 'api').toLowerCase();
const ALLOW_FIRESTORE_LEGACY = import.meta.env.VITE_ALLOW_FIRESTORE_LEGACY === 'true';

function resolveDataSource() {
  if (RAW_SOURCE === 'firestore' && import.meta.env.PROD && !ALLOW_FIRESTORE_LEGACY) {
    return 'api';
  }
  return RAW_SOURCE === 'firestore' ? 'firestore' : 'api';
}

export const DATA_SOURCE = resolveDataSource();

export function isApiDataSource() {
  return DATA_SOURCE === 'api';
}

export function isFirestoreDataSource() {
  return DATA_SOURCE === 'firestore';
}
