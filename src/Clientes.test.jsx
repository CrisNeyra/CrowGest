import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import Clientes from './pages/Clientes';

vi.mock('./components/ui/PageShell', () => ({
  default: ({ children }) => <div>{children}</div>,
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

vi.mock('./components/ui/DataTable', () => ({
  default: ({ rows, columns }) => (
    <table>
      <tbody>
        {(rows || []).map((row) => (
          <tr key={row.id}>
            {columns.map((col) => (
              <td key={col.key}>
                {typeof col.render === 'function' ? col.render(row) : row[col.key]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  ),
}));

vi.mock('./hooks/useMaestros', () => ({
  useClientes: () => ({
    clientes: [{ id: 'c1', nombre: 'Acme', email: 'acme@test.com' }],
    loading: false,
    addCliente: vi.fn(),
    updateCliente: vi.fn(),
    deleteCliente: vi.fn(),
  }),
}));

vi.mock('./context/PermissionsContext', () => ({
  usePermissions: () => ({ can: () => true }),
}));

vi.mock('./components/ui/ConfirmDialog', () => ({
  useConfirm: () => vi.fn(async () => true),
}));

describe('Clientes', () => {
  it('lista clientes cargados por el hook de maestros', () => {
    render(<Clientes />);
    expect(screen.getByText('Acme')).toBeTruthy();
    expect(screen.getByText('acme@test.com')).toBeTruthy();
  });
});
