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

function filenameFromDisposition(header) {
  if (!header) return 'reporte.bin';
  const utf = header.match(/filename\*=UTF-8''([^;]+)/i);
  if (utf?.[1]) {
    try {
      return decodeURIComponent(utf[1]);
    } catch {
      return utf[1];
    }
  }
  const ascii = header.match(/filename="?([^";]+)"?/i);
  return ascii?.[1] || 'reporte.bin';
}

export async function apiGetBlob(path) {
  if (!API_BASE) {
    throw new ApiError('VITE_API_URL no configurada', { code: 'API_NOT_CONFIGURED' });
  }
  const headers = await authHeaders();
  delete headers['Content-Type'];
  const response = await fetch(`${API_BASE}${path}`, { method: 'GET', headers });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw parseErrorResponse(data, response.status);
  }
  const blob = await response.blob();
  return { blob, filename: filenameFromDisposition(response.headers.get('Content-Disposition')) };
}

export function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

