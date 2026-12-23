// P6: mapa offline (SW-UI-04, D39), rastros por T_rastro (SIS-UBI-03) e infraestructura en el mapa
// (SW-UI-05, D46), contra el servidor real en modo demo y Chromium.
//
// El mapa de estas pruebas es sintético (scripts/mapa_sintetico.py): una zona de 6 × 6 km alrededor
// del escenario, con teselas base vacías y una ladera de relieve (curvas y sombreado). Así se prueba
// el camino completo (lista de zonas, Range, MapLibre, curvas) sin descargar datos ni depender de los
// mapas reales de la máquina. El aspecto con datos reales se revisa con capturas (sección 10 del plan).

import { spawnSync } from 'node:child_process';
import { rmSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import type { Page } from '@playwright/test';
import { entrar, expect, puertoLibre, ServidorDemo, TEMP_PW, test as base } from './servidor';

const WEB = path.resolve(fileURLToPath(new URL('..', import.meta.url)));

const test = base.extend<{ demoConMapa: ServidorDemo }>({
  demoConMapa: async ({}, usar) => {
    const puerto = await puertoLibre();
    const carpeta = path.join(TEMP_PW, `mapas-pw-${puerto}`);
    const r = spawnSync('uv', ['run', '--no-sync', '--project', '../server', 'python', '../scripts/mapa_sintetico.py', '--salida', carpeta], {
      cwd: WEB,
      encoding: 'utf-8',
    });
    expect(r.status, r.stderr).toBe(0);
    const s = new ServidorDemo(puerto, carpeta);
    await s.arrancar();
    await usar(s);
    await s.detener();
    await s.limpiar();
    rmSync(carpeta, { recursive: true, force: true, maxRetries: 10, retryDelay: 250 });
  },
});

interface Registro {
  externas: string[];
  fallidas: string[];
  errores: string[];
  rangos: { url: string; status: number }[];
  mapas: string[];
}

function registrar(page: Page, origen: string): Registro {
  const r: Registro = { externas: [], fallidas: [], errores: [], rangos: [], mapas: [] };
  page.on('request', (p) => {
    const u = p.url();
    if (!u.startsWith(origen) && !u.startsWith('blob:') && !u.startsWith('data:')) r.externas.push(u);
    if (u.includes('/mapas/')) r.mapas.push(u);
  });
  page.on('response', async (p) => {
    if (p.status() >= 400) r.fallidas.push(`${p.url()} HTTP ${p.status()}`);
    if ((await p.request().headerValue('range')) !== null) r.rangos.push({ url: p.url(), status: p.status() });
  });
  page.on('requestfailed', (p) => r.fallidas.push(`${p.url()} ${p.failure()?.errorText}`));
  page.on('console', (m) => {
    if (m.type() === 'error') r.errores.push(m.text());
  });
  page.on('pageerror', (e) => r.errores.push(e.message));
  return r;
}

/** Corta todo lo que no sea del servidor local, como con el WiFi apagado (SIS-INT-01). */
async function sinRed(page: Page, origen: string): Promise<void> {
  await page.route('**/*', (ruta) => (ruta.request().url().startsWith(origen) ? ruta.continue() : ruta.abort('internetdisconnected')));
}

async function sinDesplazamiento(page: Page, ancho: number, alto: number): Promise<void> {
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  const lista = await page.getByTestId('lista-personal').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
  expect(lista.alto).toBeLessThanOrEqual(lista.visible);
  const doc = await page.evaluate(() => ({ alto: document.documentElement.scrollHeight, ancho: document.documentElement.scrollWidth }));
  expect(doc.alto).toBeLessThanOrEqual(alto);
  expect(doc.ancho).toBeLessThanOrEqual(ancho);
}

const mapa = (page: Page) => page.getByTestId('mapa');

test('test_sw_ui_04_d39_mapa_offline_con_range_sin_red_y_sin_errores', async ({ page, demoConMapa: demo }) => {
  const reg = registrar(page, demo.url);
  await sinRed(page, demo.url);
  await entrar(page, demo.url);

  await expect(mapa(page)).toHaveAttribute('data-modo', 'topografico');
  await expect(mapa(page)).toHaveAttribute('data-zona', 'sintetica');
  await expect(page.getByTestId('mapa-topografico')).toHaveAttribute('data-listo', 'true', { timeout: 15_000 });
  await expect(page.locator('canvas.maplibregl-canvas')).toBeVisible();

  // Las teselas salen del archivo con peticiones Range (206), del mapa base y del relieve (D39).
  await expect.poll(() => reg.rangos.filter((r) => r.url.endsWith('/mapas/sintetica.base.pmtiles')).length).toBeGreaterThan(0);
  await expect.poll(() => reg.rangos.filter((r) => r.url.endsWith('/mapas/sintetica.terreno.pmtiles')).length).toBeGreaterThan(1);
  expect(reg.rangos.every((r) => r.status === 206), JSON.stringify(reg.rangos)).toBe(true);

  // Encima del mapa: la grilla UTM con sus rótulos, los 20 bomberos, los repetidores y el PM.
  await expect(page.locator('[data-marcador^="bombero:"]')).toHaveCount(20);
  await expect(page.locator('[data-marcador^="infra:"]')).toHaveCount(3);
  await expect(page.getByTestId('mapa').locator('svg text', { hasText: /^\d{6}E$/ }).first()).toBeVisible();
  await expect(page.getByTestId('atribucion-mapa')).toContainText('Mapa sintético');

  // SIS-UI-01: con el mapa, la lista de 20 sigue sin desplazamiento.
  await sinDesplazamiento(page, 1280, 800);
  await page.screenshot({ path: 'test-results/capturas/p6/operativa-sintetica-claro.png' });

  // D34: el tema oscuro rearma el estilo con los tokens, sin errores.
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.waitForTimeout(500);
  await expect(page.getByTestId('mapa-topografico')).toHaveAttribute('data-listo', 'true');
  await page.screenshot({ path: 'test-results/capturas/p6/operativa-sintetica-oscuro.png' });

  // Zoom con botones de 44 px y encuadre.
  for (const nombre of ['Acercar', 'Alejar', 'Encuadrar a todos']) {
    const b = page.getByRole('button', { name: nombre });
    expect((await b.boundingBox())!.height).toBeGreaterThanOrEqual(44);
    await b.click();
  }

  expect(reg.externas, 'peticiones fuera del origen local').toEqual([]);
  expect(reg.fallidas, 'peticiones fallidas').toEqual([]);
  expect(reg.errores, 'errores en la consola').toEqual([]);
});

test('test_d87_vista_satelite_offline_y_recordada', async ({ page, demoConMapa: demo }) => {
  const reg = registrar(page, demo.url);
  await sinRed(page, demo.url);
  await entrar(page, demo.url);
  await expect(page.getByTestId('mapa-topografico')).toHaveAttribute('data-listo', 'true', { timeout: 15_000 });

  // Por defecto, el mapa: la imagen satelital no se pide.
  await expect(mapa(page)).toHaveAttribute('data-vista', 'mapa');
  await expect(page.getByTestId('vista-mapa')).toHaveAttribute('aria-pressed', 'true');
  const satelite = () => reg.rangos.filter((r) => r.url.endsWith('/mapas/sintetica.satelite.pmtiles')).length;
  expect(satelite()).toBe(0);

  // Botones de 44 px (con guantes); la imagen sale del archivo de la zona con Range.
  const boton = page.getByTestId('vista-satelite');
  expect((await boton.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await boton.click();
  await expect(mapa(page)).toHaveAttribute('data-vista', 'satelite');
  await expect(boton).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(satelite).toBeGreaterThan(0);
  await expect(page.locator('[data-marcador^="bombero:"]')).toHaveCount(20);
  await page.screenshot({ path: 'test-results/capturas/p6/operativa-satelite-claro.png' });

  // El tema oscuro conserva la vista; al recargar, el equipo la recuerda.
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(mapa(page)).toHaveAttribute('data-vista', 'satelite');
  await page.reload();
  await expect(page.getByTestId('mapa-topografico')).toHaveAttribute('data-listo', 'true', { timeout: 15_000 });
  await expect(mapa(page)).toHaveAttribute('data-vista', 'satelite');

  await page.getByTestId('vista-mapa').click();
  await expect(mapa(page)).toHaveAttribute('data-vista', 'mapa');
  expect(reg.rangos.every((r) => r.status === 206), JSON.stringify(reg.rangos)).toBe(true);
  expect(reg.externas).toEqual([]);
  // La recarga corta el SSE abierto (/api/eventos): es esperado y no es del mapa.
  expect(reg.fallidas.filter((f) => !f.includes('/api/eventos'))).toEqual([]);
  expect(reg.errores).toEqual([]);
});

test('test_sis_ui_01_con_mapa_sin_desplazamiento_1180x820', async ({ page, demoConMapa: demo }) => {
  await page.setViewportSize({ width: 1180, height: 820 });
  await entrar(page, demo.url);
  await expect(page.getByTestId('mapa-topografico')).toHaveAttribute('data-listo', 'true', { timeout: 15_000 });
  await sinDesplazamiento(page, 1180, 820);
});

test('test_sw_ui_04_sin_pmtiles_cae_a_la_grilla_sin_errores', async ({ page, demo }) => {
  const reg = registrar(page, demo.url);
  await sinRed(page, demo.url);
  await entrar(page, demo.url);
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(mapa(page)).toHaveAttribute('data-modo', 'grilla');
  await expect(page.locator('[data-marcador^="bombero:"]')).toHaveCount(20);
  await expect(page.getByTestId('mapa').locator('svg text', { hasText: /^\d{6}E$/ }).first()).toBeVisible();
  await expect(page.getByTestId('vista-satelite')).toHaveCount(0);
  await page.waitForTimeout(1000);
  expect(await page.evaluate(() => fetch('/api/mapas').then((r) => r.json()))).toEqual({ zonas: [] });
  expect(reg.mapas, 'no se pide ningún .pmtiles').toEqual([]);
  await expect(page.locator('canvas.maplibregl-canvas')).toHaveCount(0);
  expect(reg.externas).toEqual([]);
  expect(reg.fallidas).toEqual([]);
  expect(reg.errores).toEqual([]);
});

test('test_sw_ui_04_archivo_que_no_carga_cae_a_la_grilla', async ({ page, demoConMapa: demo }) => {
  // La lista dice que hay mapa, pero el archivo no llega (borrado o dañado después de listar).
  const errores: string[] = [];
  page.on('pageerror', (e) => errores.push(e.message));
  await page.route('**/mapas/*.pmtiles', (ruta) => ruta.fulfill({ status: 404, body: '' }));
  await entrar(page, demo.url);
  await expect(mapa(page)).toHaveAttribute('data-modo', 'grilla', { timeout: 15_000 });
  await expect(page.locator('[data-marcador^="bombero:"]')).toHaveCount(20);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  expect(errores).toEqual([]);
});

/** Cantidad de puntos del rastro de un bombero (polilínea del SVG). */
async function puntosRastro(page: Page, bomberoId: number): Promise<number> {
  const r = page.locator(`[data-rastro="bombero:${bomberoId}"]`);
  if ((await r.count()) === 0) return 0;
  return ((await r.getAttribute('points')) ?? '').trim().split(/\s+/).length;
}

test('test_sis_ubi_03_rastros_segun_t_rastro', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  const araya = await demo.bomberoId('B. Araya'); // C4 patrulla: se mueve todo el despliegue

  // 30 min por defecto (tabla 4.1): un rastro por bombero que se movió.
  await expect(page.getByTestId('rastro-30m')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => page.locator('[data-rastro]').count()).toBeGreaterThanOrEqual(18);
  const en30 = await puntosRastro(page, araya);
  expect(en30).toBeGreaterThan(1);

  // 10 min: acota aún más los puntos visibles; 1 h: muestra hasta 1 hora atrás.
  await page.getByTestId('rastro-10m').click();
  await expect(page.getByTestId('rastro-10m')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => puntosRastro(page, araya)).toBeLessThanOrEqual(en30);

  await page.getByTestId('rastro-1h').click();
  await expect(page.getByTestId('rastro-1h')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => puntosRastro(page, araya)).toBeGreaterThanOrEqual(en30);
  const api = await (await fetch(`${demo.url}/api/rastros`)).json();
  expect(api.t_rastro).toBe('1h');
  expect(api.desde).not.toBeNull();

  // De vuelta a 30 min: el rastro se recorta otra vez (solo cambia lo dibujado, SIS-DAT-03).
  await page.getByTestId('rastro-30m').click();
  await expect.poll(() => puntosRastro(page, araya)).toBeLessThanOrEqual(en30 + 2);
  expect((await demo.bitacora()).filter((e) => e.tipo === 'incidente_parametros').length).toBe(3);

  // Una posición nueva por SSE alarga el rastro sin volver a pedirlo: la del mayday, que trae la hora
  // de su fix (E7, D67). En la patrulla del demo (0,1 m/s y D_mov = 12 m) una posición normal tarda
  // ~2 min. El servidor la cuenta igual: la foto de /api/rastros trae ese punto.
  const pedidos: string[] = [];
  page.on('request', (r) => {
    if (r.url().includes('/api/rastros')) pedidos.push(r.url());
  });
  const antes = await puntosRastro(page, araya);
  await demo.demo('mayday/LB-15');
  await expect.poll(() => puntosRastro(page, araya)).toBe(antes + 1);
  expect(pedidos).toEqual([]);
  const foto = await (await fetch(`${demo.url}/api/rastros`)).json();
  expect(foto.rastros[String(araya)].length).toBe(antes + 1);
});

test('test_sw_ui_05_d46_repetidores_con_bateria_y_alimentacion_y_puesto_de_mando', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  // D46: en el demo, la infraestructura emite su GNSS; el PM es la posición del gateway hasta que se
  // marque a mano (D76, P7).
  await expect(page.locator('[data-marcador^="infra:"][data-forma="repetidor"]')).toHaveCount(2);
  await expect(page.locator('[data-marcador="infra:GW-01"][data-forma="gateway"]')).toHaveCount(1);
  await expect(page.locator('[data-marcador="infra:REP-01"]')).toHaveAttribute('aria-label', 'REP-01 (ext.)');
  await expect(page.locator('[data-marcador="infra:REP-02"]')).toHaveAttribute('aria-label', /^REP-02 \(\d+%\)$/);
  await expect(page.locator('[data-marcador="infra:GW-01"]')).toHaveAttribute('aria-label', 'Puesto de Mando');
  // Con el PM ubicado, el banner del mayday da distancia y rumbo desde el PM.
  await expect(page.getByTestId('banner-mayday')).toContainText(/\d+ m al [NSEO]{1,2} del PM/);
});
