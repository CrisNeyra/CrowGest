import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import Login from './pages/Login';

vi.mock('./firebase', () => ({ auth: null }));
vi.mock('./context/AuthContext', () => ({
  useAuth: () => ({ loginDemo: vi.fn() }),
}));

describe('Login', () => {
  it('asocia labels y muestra el botón de iniciar sesión', () => {
    render(<Login />);
    expect(screen.getByLabelText(/correo electrónico/i)).toBeTruthy();
    expect(screen.getByLabelText(/contraseña/i)).toBeTruthy();
    expect(screen.getByRole('button', { name: /iniciar sesión/i })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /iniciar sesión/i }));
  });
});
