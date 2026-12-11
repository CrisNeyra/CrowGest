export type ClienteForm = {
  nombre: string;
  cuit: string;
  direccion: string;
  telefono: string;
  email: string;
};

export type ProductoForm = {
  codigo: string;
  nombre: string;
  descripcion: string;
  precio: string;
  costo: string;
  stock: string;
  stockMinimo: string;
  categoria: string;
};

export type ProveedorForm = {
  nombre: string;
  cuit: string;
  direccion: string;
  telefono: string;
  email: string;
  contacto: string;
  banco: string;
  cbu: string;
  aliasCbu: string;
  titularCuenta: string;
};

export type MaestroTab = 'vendedores' | 'condiciones' | 'tipos' | 'bonificaciones';
