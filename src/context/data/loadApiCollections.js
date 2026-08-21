import {
  fetchClientes, fetchProductos, fetchProveedores,
  fetchVendedores, fetchCondicionesVenta, fetchTiposComprobante, fetchBonificaciones,
  fetchAuditoria,
} from '../../api/maestrosApi';
import { fetchPedidos, fetchPresupuestos, fetchRemitos, fetchMostrador } from '../../api/ventasApi';
import { fetchMovimientos } from '../../api/inventarioApi';
import { fetchComprobantes } from '../../api/comprobantesApi';
import {
  fetchComprobantesProveedor,
  fetchOrdenesCompra,
  fetchRemitosCompra,
} from '../../api/comprasApi';
import {
  fetchCuentasTesoreria,
  fetchMovimientosTesoreria,
  fetchPagos,
  fetchImportacionesBancarias,
} from '../../api/tesoreriaApi';

/** Carga las colecciones migradas a FastAPI en un solo round-trip paralelo. */
export async function loadApiCollections() {
  const [
    clientes,
    productos,
    proveedores,
    presupuestos,
    pedidos,
    remitos,
    movimientos,
    facturas,
    ordenesCompra,
    remitosCompra,
    comprobantesProveedor,
    cuentasTesoreria,
    movimientosTesoreria,
    pagos,
    vendedores,
    condicionesVenta,
    tiposComprobante,
    bonificaciones,
    ventas,
    importacionesBancarias,
    auditLog,
  ] = await Promise.all([
    fetchClientes(),
    fetchProductos(),
    fetchProveedores(),
    fetchPresupuestos(),
    fetchPedidos(),
    fetchRemitos(),
    fetchMovimientos(),
    fetchComprobantes(),
    fetchOrdenesCompra(),
    fetchRemitosCompra(),
    fetchComprobantesProveedor(),
    fetchCuentasTesoreria(),
    fetchMovimientosTesoreria(),
    fetchPagos(),
    fetchVendedores(),
    fetchCondicionesVenta(),
    fetchTiposComprobante(),
    fetchBonificaciones(),
    fetchMostrador(),
    fetchImportacionesBancarias(),
    fetchAuditoria().catch(() => []),
  ]);
  return {
    clientes,
    productos,
    proveedores,
    presupuestos,
    pedidos,
    remitos,
    movimientos,
    facturas,
    ordenesCompra,
    remitosCompra,
    comprobantesProveedor,
    cuentasTesoreria,
    movimientosTesoreria,
    pagos,
    vendedores,
    condicionesVenta,
    tiposComprobante,
    bonificaciones,
    ventas,
    importacionesBancarias,
    auditLog,
  };
}
