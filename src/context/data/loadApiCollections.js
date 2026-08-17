import { fetchClientes, fetchProductos, fetchProveedores } from '../../api/maestrosApi';
import { fetchPedidos, fetchPresupuestos, fetchRemitos } from '../../api/ventasApi';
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
  };
}
