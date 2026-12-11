import { apiGet, apiPatch } from './httpClient';

export function asignarRolApi(uid, rol) {
  return apiPatch(`/api/v1/usuarios/${encodeURIComponent(uid)}/rol`, { rol });
}

export function fetchUsuarioActual() {
  return apiGet('/api/v1/usuarios/me');
}

export function fetchUsuariosApi() {
  return apiGet('/api/v1/usuarios');
}
