export type OrdenCompraEstado =
  | 'pending'
  | 'authorized'
  | 'partial'
  | 'received'
  | 'cancelled';

export type OrdenCompraResumen = {
  id: string;
  numero: string;
  proveedorId: string;
  fecha?: string;
  estado: OrdenCompraEstado | string;
  total?: number;
  neto?: number;
  iva?: number;
  items?: unknown[];
};
