// P5b: App de la tablet (D40) — GET /api/version, código QR offline en Vista Técnica RF,
// flujo de conexión de tablet (?cliente=tablet) con URL recordada en localStorage y bloqueo
// por versión de contrato B4 incompatible ("Actualiza la app de la tablet").

import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { entrar, expect, test } from './servidor';

const DIR_CAPTURAS = process.env.P5B_CAPTURAS_DIR ?? 'test-results/capturas/p5b';
mkdirSync(DIR_CAPTURAS, { recursive: true });

test('test_p5b_api_version_y_qr_offline_en_vista_rf', async ({ page, demo }) => {
  const externas: string[] = [];
  const errores: string[] = [];

  page.on('request', (r) => {
    const u = r.url();
    if (!u.startsWith(demo.url) && !u.startsWith('blob:') && !u.startsWith('data:')) {
      externas.push(u);
    }
  });
  page.on('pageerror', (e) => errores.push(e.message));
  page.on('console', (m) => {
    if (m.type() === 'error') errores.push(m.text());
  });

  // 1. Verificar el endpoint real GET /api/version.
  const resp = await fetch(`${demo.url}/api/version`);
  expect(resp.status).toBe(200);
  const version = (await resp.json()) as {
    servicio: string;
    servidor: string;
    contrato_b4: number;
    urls_lan: string[];
  };
  expect(version.servicio).toBe('lora-beacon');
  expect(version.contrato_b4).toBe(1);
  expect(Array.isArray(version.urls_lan)).toBe(true);

  // Si la máquina de pruebas no tuviera interfaz LAN activa, inyectamos una URL LAN local
  // para comprobar igual el QR SVG y el selector sin perder la validación real previa.
  if (version.urls_lan.length === 0) {
    await page.route('**/api/version', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          ...version,
          urls_lan: [`http://192.168.43.10:${demo.puerto}`],
        }),
      });
    });
  }

  // 2. Entrar como operador RF y comprobar la tarjeta "Conexión de tablet (WiFi local)" con QR SVG.
  await entrar(page, demo.url, 'operador_rf');
  await expect(page.getByTestId('pantalla-rf')).toBeVisible();

  const tarjetaTablet = page.getByTestId('rf-conexion-tablet');
  await expect(tarjetaTablet).toBeVisible();
  await expect(tarjetaTablet).toContainText('Conexión de tablet (WiFi local)');
  await expect(page.getByTestId('rf-tablet-url')).toContainText(/^http:\/\/.+:\d+$/);

  const svgQr = page.getByTestId('rf-tablet-qr').locator('svg');
  await expect(svgQr).toBeVisible();
  await expect(svgQr.locator('path')).toHaveAttribute('d', /M\d+ \d+h1v1h-1z/);

  await tarjetaTablet.scrollIntoViewIfNeeded();
  await page.screenshot({
    path: path.join(DIR_CAPTURAS, 'p5b-rf-qr.png'),
  });

  expect(externas, '0 peticiones externas en Vista RF con QR').toEqual([]);
  expect(errores, '0 errores en consola').toEqual([]);
});

test('test_p5b_tablet_conexion_manual_y_url_recordada', async ({ page, demo }) => {
  // Simula el arranque limpio de la app de la tablet (?cliente=tablet) sin URL guardada.
  await page.goto(`${demo.url}/?cliente=tablet`);

  const pantallaConexion = page.getByTestId('pantalla-conexion-tablet');
  await expect(pantallaConexion).toBeVisible();
  await expect(page.getByTestId('tablet-bloque-mdns')).toBeVisible();
  await expect(page.getByTestId('tablet-escanear-qr')).toBeVisible();

  // Ingreso manual de la URL del servidor local.
  await page.getByTestId('tablet-url-input').fill(demo.url);
  await page.getByTestId('tablet-conectar-manual').click();

  // Debe guardar la URL en localStorage y pasar a la pantalla de perfil conectada al servidor.
  await expect(page.getByTestId('pantalla-perfil')).toBeVisible();
  await expect(page.getByTestId('perfil-ci')).toBeEnabled();
  const guardada = await page.evaluate(() => localStorage.getItem('lora_beacon.url_servidor'));
  expect(guardada).toBe(demo.url);

  // Entrar a la vista operativa.
  await page.getByTestId('perfil-ci').click();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);

  // Al recargar, recuerda la URL y entra directo a la operativa sin volver a pedir dirección.
  await page.reload();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('pantalla-conexion-tablet')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
});

test('test_p5b_bloquea_operacion_si_contrato_b4_es_incompatible', async ({ page, demo }) => {
  let pidioSse = false;
  page.on('request', (r) => {
    if (r.url().includes('/api/eventos')) pidioSse = true;
  });

  // Guardamos previamente la URL en localStorage para simular la tablet abriendo contra un servidor
  // con versión de contrato B4 incompatible.
  await page.addInitScript((urlServidor) => {
    localStorage.setItem('lora_beacon.url_servidor', urlServidor);
  }, demo.url);

  await page.route('**/api/version', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        servicio: 'lora-beacon',
        servidor: '9.0.0',
        contrato_b4: 99,
        urls_lan: [],
      }),
    });
  });

  await page.goto(`${demo.url}/?cliente=tablet`);

  const bloqueo = page.getByTestId('pantalla-actualizar-app');
  await expect(bloqueo).toBeVisible();
  await expect(bloqueo).toContainText('Actualiza la app de la tablet');
  await expect(page.getByTestId('version-recibida')).toHaveText('v99');

  // No debe abrir el SSE ni permitir entrar a perfil u operativa.
  await expect(page.getByTestId('pantalla-perfil')).toHaveCount(0);
  await expect(page.getByTestId('pantalla-operativa')).toHaveCount(0);
  expect(pidioSse).toBe(false);

  await page.screenshot({
    path: path.join(DIR_CAPTURAS, 'p5b-actualizar-app.png'),
    fullPage: true,
  });
});

test('test_p8a_datos_simulados_sin_demo_muestra_chip_sin_barra_simulador', async ({ page, demo }) => {
  await page.route('**/api/estado', async (route) => {
    const resp = await route.fetch();
    const data = (await resp.json()) as Record<string, unknown>;
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ ...data, demo: false, datos_simulados: true }),
    });
  });

  await entrar(page, demo.url, 'ci');
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('datos-simulados')).toHaveCount(0);
  await expect(page.getByTestId('datos-simulados-barra')).toBeVisible();
  await expect(page.getByTestId('barra-simulador')).toHaveCount(0);

  await page.getByTestId('nav-cuadrillas').click();
  await expect(page.getByTestId('pantalla-cuadrillas')).toBeVisible();
  await expect(page.getByTestId('datos-simulados-barra')).toBeVisible();

  await page.getByTestId('nav-rf').click();
  await expect(page.getByTestId('pantalla-rf')).toBeVisible();
  await expect(page.getByTestId('datos-simulados-barra')).toBeVisible();
});
