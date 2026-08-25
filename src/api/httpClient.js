import { auth } from '../firebase';
import { isApiDataSource } from '../config/dataSource';
import { DEMO_ACCESS, isDemoAccessEnabled } from '../config/demoAccess';

const API_BASE = import.meta.env.VITE_API_URL?.replace(/\/$/, '') || '';

export function isApiEnabled() {
  return Boolean(API_BASE);
}

export function isFullApiMode() {
  return isApiEnabled() && isApiDataSource();
}

async function authHeaders() {
  const user = auth?.currentUser;
  const headers = { 'Content-Type': 'application/json' };
  if (user) {
    const token = await user.getIdToken();
    headers.Authorization = `Bearer ${token}`;
    return headers;
  }
  try {
    if (isDemoAccessEnabled() && sessionStorage.getItem('crowgest-demo-session') === '1' && DEMO_ACCESS.token) {
      headers.Authorization = `Bearer ${DEMO_ACCESS.token}`;
    }
  } catch {
    /* ignore */
  }
  return headers;
}

export class ApiError extends Error {
  constructor(message, { code, status } = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

function parseErrorResponse(data, status) {
  const detail = data?.detail;
  const message =
    typeof detail === 'string'
      ? detail
      : detail?.detail || data?.message || `Error HTTP ${status}`;
  const code = typeof detail === 'object' ? detail?.code : data?.code;
  return new ApiError(message, { code, status });
}

export async function apiFetch(path, options = {}) {
  if (!API_BASE) {
    throw new ApiError('VITE_API_URL no configurada', { code: 'API_NOT_CONFIGURED' });
  }
  const headers = await authHeaders();
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { ...headers, ...options.headers },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw parseErrorResponse(data, response.status);
  }
  return data;
}

export async function apiGet(path) {
  return apiFetch(path, { method: 'GET' });
}

export async function apiPost(path, body) {
  return apiFetch(path, { method: 'POST', body: JSON.stringify(body) });
}

export async function apiPatch(path, body) {
  return apiFetch(path, { method: 'PATCH', body: JSON.stringify(body) });
}

export async function apiDelete(path) {
  return apiFetch(path, { method: 'DELETE' });
}
