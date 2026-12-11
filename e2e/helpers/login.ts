import { expect } from '@playwright/test';

export async function loginDemo(page) {
  await page.goto('/login');
  await page.getByLabel(/correo electrónico/i).fill('demo@crowgest.local');
  await page.getByLabel(/contraseña/i).fill('demo-local');
  await page.getByRole('button', { name: /iniciar sesión/i }).click();
  await expect(page).not.toHaveURL(/\/login/, { timeout: 15_000 });
}
