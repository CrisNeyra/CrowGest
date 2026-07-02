import { useQuery } from '@tanstack/react-query';
import { apiGet, apiPost } from './httpClient';

const MOVIMIENTOS_KEY = ['inventario', 'movimientos'];

export function mapMovimientoFromApi(row) {
  const cantidad = Number(row.cantidad ?? 0);
  return {
    id: row.id,
    tipo: row.tipo === 'ajuste_manual' ? 'ajuste_stock' : row.tipo,
    productoId: row.producto_id,
    productoNombre: row.producto_nombre || '',
    cantidad,
    stockAnterior: row.stock_anterior,
    stockNuevo: row.stock_nuevo,
    referencia: row.referencia_id || row.id,
    referenciaTipo: row.referencia_tipo || null,
    motivo: row.motivo || '',
    descripcion: row.motivo || row.tipo,
    fecha: row.created_at,
    createdAt: row.created_at,
  };
}

export function mapApiMovimientosToKardex(movimientos, productos = []) {
  return movimientos
    .map((mov) => {
      const cantidad = Number(mov.cantidad ?? 0);
      return {
        id: mov.id,
        productoId: mov.productoId,
        fecha: mov.fecha,
        tipo: mov.tipo,
        concepto: mov.descripcion || mov.motivo || mov.tipo,
        referencia: mov.referencia || mov.id,
        entrada: cantidad > 0 ? Math.abs(cantidad) : 0,
        salida: cantidad < 0 ? Math.abs(cantidad) : 0,
        cantidad,
        costoUnitario: productos.find((p) => p.id === mov.productoId)?.costo || 0,
      };
    })
    .sort((a, b) => new Date(a.fecha) - new Date(b.fecha));
}

export function useMovimientosQuery({ enabled = true, productoId } = {}) {
  return useQuery({
    queryKey: [...MOVIMIENTOS_KEY, productoId || 'all'],
    enabled,
    queryFn: async () => {
      const params = productoId ? `?producto_id=${encodeURIComponent(productoId)}` : '';
      const rows = await apiGet(`/api/v1/inventario/movimientos${params}`);
      return rows.map(mapMovimientoFromApi);
    },
  });
}

export async function fetchMovimientos(productoId) {
  const params = productoId ? `?producto_id=${encodeURIComponent(productoId)}` : '';
  const rows = await apiGet(`/api/v1/inventario/movimientos${params}`);
  return rows.map(mapMovimientoFromApi);
}

export async function ajustarStockApi({ productoId, cantidad, motivo }) {
  const result = await apiPost('/api/v1/inventario/ajustes', {
    producto_id: productoId,
    cantidad: String(cantidad),
    motivo,
  });
  return {
    movimiento: mapMovimientoFromApi(result.movimiento),
    stockAnterior: result.stock_anterior,
    stockNuevo: result.stock_nuevo,
  };
}
