import { test, expect } from '@playwright/test';

test.describe('UI smoke', () => {
  test('página de login carga', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByRole('heading', { name: /bienvenido/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /iniciar sesión/i })).toBeVisible();
  });

  test('login demo muestra el dashboard y pedidos', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/correo electrónico/i).fill('demo@crowgest.local');
    await page.getByLabel(/contraseña/i).fill('demo-local');
    await page.getByRole('button', { name: /iniciar sesión/i }).click();
    await expect(page).not.toHaveURL(/\/login/);
    await page.goto('/pedidos');
    await expect(page).not.toHaveURL(/\/login/);
    await expect(page.getByRole('heading', { name: /^pedidos$/i })).toBeVisible({ timeout: 15_000 });
  });
});
