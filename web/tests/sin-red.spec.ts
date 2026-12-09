import { expect, test } from '@playwright/test';

// SIS-INT-01 / SW-UI-01 / A1: la página carga entera desde el servidor local, sin pedir nada fuera.
// Desde P4 la interfaz mantiene abierto el SSE (/api/eventos), así que no se espera "networkidle":
// se espera a que la pantalla muestre el estado que vino del servidor.
test('test_sis_int_01_sin_peticiones_fuera_del_origen_local', async ({ page, baseURL }) => {
  const peticiones: string[] = [];
  const fallidas: string[] = [];
  const errores: string[] = [];
  page.on('request', (r) => peticiones.push(r.url()));
  page.on('requestfailed', (r) => fallidas.push(`${r.url()} ${r.failure()?.errorText}`));
  page.on('response', (r) => {
    if (r.status() >= 400) fallidas.push(`${r.url()} HTTP ${r.status()}`);
  });
  page.on('console', (m) => {
    if (m.type() === 'error') errores.push(m.text());
  });
  page.on('pageerror', (e) => errores.push(e.message));

  // Cualquier petición fuera del origen local se corta, como con el WiFi apagado.
  await page.route('**/*', (ruta) =>
    ruta.request().url().startsWith(baseURL!) ? ruta.continue() : ruta.abort('internetdisconnected'),
  );

  await page.goto('/');
  await expect(page.getByTestId('perfil-ci')).toBeEnabled(); // GET /api/estado respondió
  await page.evaluate(() => document.fonts.ready);
  await expect.poll(() => peticiones.some((u) => u.includes('/api/eventos'))).toBe(true); // SSE abierto

  const externas = peticiones.filter((u) => !u.startsWith(baseURL!));
  expect(externas, 'peticiones fuera del origen local').toEqual([]);
  expect(fallidas, 'peticiones fallidas').toEqual([]);
  expect(errores, 'errores en la consola').toEqual([]);

  // La fuente Inter viene del paquete local y queda cargada.
  expect(peticiones.some((u) => /\/assets\/inter-latin-\d+-normal-.*\.woff2$/.test(u))).toBe(true);
  expect(await page.evaluate(() => document.fonts.check('600 16px Inter'))).toBe(true);
});

// Tokens U2 copiados de la maqueta: el lienzo cambia entre modo claro y oscuro (SW-UI-10, D34).
test('test_sw_ui_10_tokens_modo_claro_y_oscuro', async ({ page }) => {
  await page.goto('/');
  const fondo = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);

  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect.poll(fondo).toBe('rgb(244, 245, 247)'); // --gris-50

  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect.poll(fondo).toBe('rgb(10, 10, 10)'); // --gris-950 (D94 Carbón Neutro)

  // La franja de identidad usa el rojo institucional, que cambia de tono en oscuro.
  await expect(page.getByTestId('franja-institucional')).toHaveCSS('background-color', 'rgb(227, 88, 108)'); // --rojo-institucional-300
});
