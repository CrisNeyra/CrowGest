/** Feature flag: fuente de datos del frontend. */
export const DATA_SOURCE = import.meta.env.VITE_DATA_SOURCE || 'firestore';

export function isApiDataSource() {
  return DATA_SOURCE === 'api';
}

export function isFirestoreDataSource() {
  return !isApiDataSource();
}
