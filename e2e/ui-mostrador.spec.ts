/**
 * Checklist manual (complemento de este spec):
 * 1. Mostrador: cliente + ítem con stock → Confirmar venta (sin factura fiscal).
 * 2. Toast de remito + link Facturar; el pedido aparece en A Facturar (origen Mostrador, remito).
 * 3. Facturar → Historial → Fiscal AFIP → CAE (cubierto por ui-flujo-venta.spec.ts).
 */
import { test, expect } from '@playwright/test';
import { loginDemo } from './helpers/login';

const API = process.env.E2E_API_URL || 'http://localhost:8000';

test.describe('UI mostrador', () => {
  test('venta de mostrador aparece en A Facturar', async ({ page, request }) => {
    test.setTimeout(120_000);
    const suffix = Date.now();
    const clienteRes = await request.post(`${API}/api/v1/maestros/clientes`, {
      data: {
        nombre: `E2E Mostrador Cli ${suffix}`,
        email: `e2e-mos-${suffix}@test.com`,
      },
    });
    expect(clienteRes.ok()).toBeTruthy();
    const cliente = await clienteRes.json();

    const productoRes = await request.post(`${API}/api/v1/maestros/productos`, {
      data: {
        nombre: `E2E Mostrador Prod ${suffix}`,
        precio: '150',
        stock: 8,
      },
    });
    expect(productoRes.ok()).toBeTruthy();

    await loginDemo(page);
    await page.goto('/ventas');
    await expect(page.getByRole('heading', { name: /^mostrador$/i })).toBeVisible({
      timeout: 15_000,
    });
    await page.getByRole('button', { name: /nueva venta/i }).click();
    await page.locator('select').first().selectOption({ label: cliente.nombre });
    await page.getByText(`E2E Mostrador Prod ${suffix}`).click();
    await page.getByRole('button', { name: /confirmar venta \(sin factura fiscal\)/i }).click();
    await expect(page.getByText(/V-/i).first()).toBeVisible({ timeout: 20_000 });

    await page.goto('/pedidos-a-facturar');
    await expect(page.getByRole('heading', { name: /a facturar/i })).toBeVisible();
    await expect(page.getByText(cliente.nombre).first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByText('Mostrador').first()).toBeVisible();
    await expect(page.getByText(/REM-/i).first()).toBeVisible();
  });
});
