import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import Pedidos from './pages/Pedidos';

vi.mock('./components/ui/PageShell', () => ({
  default: ({ children, title }) => (
    <div>
      <h1>{title}</h1>
      {children}
    </div>
  ),
}));

vi.mock('./components/ui/FilterBar', () => {
  function FilterBar({ children }) {
    return <div>{children}</div>;
  }
  function FilterBarGroup({ children }) {
    return <div>{children}</div>;
  }
  FilterBar.Group = FilterBarGroup;
  return { default: FilterBar };
});

vi.mock('./components/ventas/DocumentItemsModal', () => ({
  default: () => null,
}));

vi.mock('./hooks/useVentas', () => ({
  useVentas: () => ({
    pedidos: [
      {
        id: 'p1',
        numero: 'PED-000001',
        clienteId: 'c1',
        estado: 'pending',
        total: 100,
        items: [],
      },
    ],
    addPedido: vi.fn(),
    autorizarPedido: vi.fn(),
    cancelarPedido: vi.fn(),
  }),
}));

vi.mock('./hooks/useMaestros', () => ({
  useClientes: () => ({
    clientes: [{ id: 'c1', nombre: 'Cliente Demo' }],
  }),
  useProductos: () => ({ productos: [] }),
  useCatalogosComerciales: () => ({
    vendedores: [],
    condicionesVenta: [],
    bonificaciones: [],
  }),
}));

vi.mock('./context/PermissionsContext', () => ({
  usePermissions: () => ({ can: () => true }),
}));

vi.mock('./components/ui/ConfirmDialog', () => ({
  useConfirm: () => vi.fn(async () => true),
}));

describe('Pedidos', () => {
  it('muestra el pedido pendiente y el control de autorizar', () => {
    render(<Pedidos />);
    expect(screen.getByText('PED-000001')).toBeTruthy();
    expect(screen.getByTitle('Autorizar pedido')).toBeTruthy();
    fireEvent.click(screen.getByTitle('Autorizar pedido'));
  });
});
