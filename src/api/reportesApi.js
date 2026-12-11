import { useQuery } from '@tanstack/react-query';
import { apiGet, apiGetBlob, isApiEnabled, isFullApiMode } from './httpClient';

export const REPORTES_KEY = ['reportes'];

function toQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return;
    search.set(key, String(value));
  });
  const qs = search.toString();
  return qs ? `?${qs}` : '';
}

export function mapComisionFromApi(row) {
  return {
    vendedorId: row.vendedor_id,
    vendedor: row.vendedor,
    comisionPorcentaje: Number(row.comision_porcentaje ?? 0),
    operaciones: Number(row.operaciones ?? 0),
    baseFacturada: Number(row.base_facturada ?? 0),
    baseCobrada: Number(row.base_cobrada ?? 0),
    baseAcreditada: Number(row.base_acreditada ?? 0),
    baseSinAcreditar: Number(row.base_sin_acreditar ?? 0),
    baseProductos: Number(row.base_productos ?? 0),
    baseCalculo: Number(row.base_calculo ?? 0),
    comision: Number(row.comision ?? 0),
  };
}

export function mapDetalleFromApi(row) {
  return {
    id: row.id,
    fecha: row.fecha,
    comprobante: row.comprobante,
    tipo: row.tipo,
    base: Number(row.base ?? 0),
    comision: Number(row.comision ?? 0),
  };
}

export function fetchComisiones(params) {
  return apiGet(`/api/v1/comisiones${toQuery(params)}`);
}

export function fetchComisionesDetalle(params) {
  return apiGet(`/api/v1/reportes/comisiones/detalle${toQuery(params)}`);
}

export function fetchTablaReporte(tipo, params) {
  return apiGet(`/api/v1/reportes/tablas/${encodeURIComponent(tipo)}${toQuery(params)}`);
}

export async function downloadReporteExport(params) {
  return apiGetBlob(`/api/v1/reportes/export${toQuery(params)}`);
}

export function useComisionesQuery(params, options = {}) {
  const enabled = isFullApiMode() && isApiEnabled() && options.enabled !== false;
  return useQuery({
    queryKey: [...REPORTES_KEY, 'comisiones', params],
    queryFn: async () => {
      const page = await fetchComisiones(params);
      return {
        items: (page.items || []).map(mapComisionFromApi),
        totales: {
          operaciones: Number(page.totales?.operaciones ?? 0),
          baseCalculo: Number(page.totales?.base_calculo ?? 0),
          comision: Number(page.totales?.comision ?? 0),
        },
        total: Number(page.total ?? 0),
        page: Number(page.page ?? 1),
        pageSize: Number(page.page_size ?? 20),
      };
    },
    enabled,
  });
}

export function useComisionesDetalleQuery(params, options = {}) {
  const enabled =
    isFullApiMode() && isApiEnabled() && Boolean(params?.vendedor_id) && options.enabled !== false;
  return useQuery({
    queryKey: [...REPORTES_KEY, 'comisiones-detalle', params],
    queryFn: async () => {
      const rows = await fetchComisionesDetalle(params);
      return rows.map(mapDetalleFromApi);
    },
    enabled,
  });
}

export const TABLAS_API = new Set([
  'ventas_cliente',
  'ventas_producto',
  'ventas_vendedor',
  'pedidos_estado',
  'facturacion_deuda',
  'ranking_clientes',
  'deuda_clientes',
]);

export function useTablaReporteQuery(tipo, params, options = {}) {
  const enabled =
    isFullApiMode() &&
    isApiEnabled() &&
    TABLAS_API.has(tipo) &&
    options.enabled !== false;
  return useQuery({
    queryKey: [...REPORTES_KEY, 'tabla', tipo, params],
    queryFn: () => fetchTablaReporte(tipo, params),
    enabled,
  });
}
