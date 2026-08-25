import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Login from './pages/Login';

const demoState = { enabled: false };

vi.mock('./firebase', () => ({ auth: null }));
vi.mock('./context/AuthContext', () => ({
  useAuth: () => ({ loginDemo: vi.fn() }),
}));
vi.mock('./config/demoAccess', () => ({
  isDemoAccessEnabled: () => demoState.enabled,
  isDemoUser: () => false,
  DEMO_ACCESS: {
    email: 'demo@crowgest.local',
    password: 'demo-local',
    token: 'crowgest-demo-dev',
    role: 'supervisor',
  },
}));

describe('Login', () => {
  beforeEach(() => {
    demoState.enabled = false;
  });

  it('asocia labels y muestra el botón de iniciar sesión', () => {
    render(<Login />);
    expect(screen.getByLabelText(/correo electrónico/i)).toBeTruthy();
    expect(screen.getByLabelText(/contraseña/i)).toBeTruthy();
    expect(screen.getByRole('button', { name: /iniciar sesión/i })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /iniciar sesión/i }));
  });

  it('no pinta la contraseña demo si el acceso demo está apagado', () => {
    render(<Login />);
    expect(screen.queryByText(/demo-local/)).toBeNull();
  });

  it('muestra el usuario demo pero nunca la contraseña', () => {
    demoState.enabled = true;
    render(<Login />);
    expect(screen.getByText('demo@crowgest.local')).toBeTruthy();
    expect(screen.queryByText('demo-local')).toBeNull();
  });
});
