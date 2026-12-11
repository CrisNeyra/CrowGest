export type PedidoEstado = 'pending' | 'authorized' | 'cancelled' | 'invoiced';

export type PresupuestoEstado = 'vigente' | 'convertido' | 'anulado';

export type PresupuestoVenta = {
  id: string;
  numero: string;
  clienteId: string;
  vendedorNombre?: string | null;
  condicionVentaNombre?: string | null;
  fecha?: string;
  validezHasta?: string | null;
  items?: unknown[];
  total: number;
  estado: PresupuestoEstado | string;
};

export type LineaCarrito = {
  productoId: string;
  nombre: string;
  precio: number;
  cantidad: number;
  stockDisponible: number;
};

export type ProductoCatalogo = {
  id: string;
  nombre: string;
  codigo?: string;
  precio: number;
  stock: number;
  stockMinimo?: number;
};

export type ClienteCatalogo = {
  id: string;
  nombre: string;
};

export type VentaMostrador = {
  id: string;
  numero: string;
  clienteId: string;
  fecha?: string;
  items: Array<{ productoId?: string; cantidad?: number }>;
  total: number;
  estado?: string;
  pedidoId?: string | null;
};

export type PedidoVenta = {
  id: string;
  numero: string;
  clienteId: string;
  clienteNombre?: string;
  presupuestoNumero?: string | null;
  remitoId?: string | null;
  remitoNumero?: string | null;
  estado: PedidoEstado | string;
  total: number;
  items?: unknown[];
  fecha?: string;
  observaciones?: string;
  canal?: string | null;
};

export type FacturaResumen = {
  id: string;
  pedidoId?: string | null;
  cae?: string | null;
};
