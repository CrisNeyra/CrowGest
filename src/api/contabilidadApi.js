import { apiGet, apiPost } from './httpClient';

export async function fetchPlanCuentas() {
  return apiGet('/api/v1/contabilidad/plan');
}

export async function fetchPeriodos() {
  return apiGet('/api/v1/contabilidad/periodos');
}

export async function fetchAsientos() {
  return apiGet('/api/v1/contabilidad/asientos');
}

export async function fetchDiario() {
  return apiGet('/api/v1/contabilidad/diario');
}

export async function fetchMayor(cuentaCodigo) {
  return apiGet(`/api/v1/contabilidad/mayor?cuenta=${encodeURIComponent(cuentaCodigo)}`);
}

export async function fetchBalance() {
  return apiGet('/api/v1/contabilidad/balance');
}

export async function fetchIvaVentas() {
  return apiGet('/api/v1/contabilidad/iva/ventas');
}

export async function fetchIvaCompras() {
  return apiGet('/api/v1/contabilidad/iva/compras');
}

export async function createAsientoApi(payload) {
  return apiPost('/api/v1/contabilidad/asientos', payload);
}

export async function cerrarPeriodoApi(periodoId) {
  return apiPost(`/api/v1/contabilidad/periodos/${periodoId}/cerrar`, {});
}
