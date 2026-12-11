import { test, expect } from '@playwright/test';
import { loginDemo } from './helpers/login';

const API = process.env.E2E_API_URL || 'http://localhost:8000';

async function seedPedido(request: import('@playwright/test').APIRequestContext) {
  const suffix = Date.now();
  const clienteRes = await request.post(`${API}/api/v1/maestros/clientes`, {
    data: {
      nombre: `E2E UI Cliente ${suffix}`,
      direccion: 'Calle Falsa 123',
      email: `e2e-ui-${suffix}@test.com`,
    },
  });
  expect(clienteRes.ok()).toBeTruthy();
  const cliente = await clienteRes.json();

  const productoRes = await request.post(`${API}/api/v1/maestros/productos`, {
    data: {
      nombre: `E2E UI Prod ${suffix}`,
      precio: '200',
      stock: 20,
    },
  });
  expect(productoRes.ok()).toBeTruthy();
  const producto = await productoRes.json();

  const pedidoRes = await request.post(`${API}/api/v1/ventas/pedidos`, {
    data: {
      cliente_id: cliente.id,
      cliente_nombre: cliente.nombre,
      items: [
        {
          producto_id: producto.id,
          cantidad: '1',
          precio_unitario: '200',
          subtotal: '200',
          nombre: producto.nombre,
        },
      ],
    },
  });
  expect(pedidoRes.ok()).toBeTruthy();
  const pedido = await pedidoRes.json();
  return { cliente, producto, pedido };
}

test.describe('UI flujo venta autenticado', () => {
  test('pedido autorizado → remito → factura → CAE simulado', async ({ page, request }) => {
    test.setTimeout(120_000);
    const seeded = await seedPedido(request);
    const nro = seeded.pedido.numero;

    await loginDemo(page);

    await page.goto('/pedidos');
    await expect(page.getByRole('heading', { name: /^pedidos$/i })).toBeVisible({ timeout: 15_000 });
    const filaPedido = page.locator('tr', { hasText: nro });
    await expect(filaPedido).toBeVisible({ timeout: 20_000 });
    await filaPedido.getByTitle('Autorizar pedido').click();
    await page.getByRole('button', { name: /^confirmar$/i }).click();
    await expect(filaPedido.getByText('Autorizado')).toBeVisible({ timeout: 15_000 });

    await page.goto('/remitos');
    await expect(page.getByRole('heading', { name: /^remitos$/i })).toBeVisible();
    const filaRemito = page.locator('tr', { hasText: nro });
    await expect(filaRemito).toBeVisible({ timeout: 20_000 });
    await filaRemito.getByRole('button', { name: /^emitir$/i }).click();
    await page.getByRole('button', { name: /^confirmar$/i }).click();
    await expect(page.getByText(/REM-/i).first()).toBeVisible({ timeout: 15_000 });

    await page.goto('/pedidos-a-facturar');
    await expect(page.getByRole('heading', { name: /a facturar/i })).toBeVisible();
    const filaFacturar = page.locator('tr', { hasText: nro });
    await expect(filaFacturar).toBeVisible({ timeout: 20_000 });
    await filaFacturar.getByRole('button', { name: /^facturar$/i }).click();
    await page.getByRole('button', { name: /confirmar factura/i }).click();
    await page.getByRole('button', { name: /fiscal afip/i }).click();
    await page.getByRole('button', { name: /emitir cae/i }).first().click();
    await expect(page.getByText(/cae simulado/i)).toBeVisible();
    await page.getByRole('button', { name: /confirmar emisión/i }).click();
    await expect(page.getByText(/comprobante emitido/i)).toBeVisible({ timeout: 20_000 });
    await expect(page.getByRole('button', { name: /emitidos \(/i })).toBeVisible({ timeout: 20_000 });
    await page.getByRole('button', { name: /emitidos \(/i }).click();
    await expect(page.getByRole('button', { name: /^nc$/i })).toBeVisible({ timeout: 15_000 });
  });
});
