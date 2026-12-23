// P9c (D107, D119, C-040, C-042): contadores en retrato, audio del mayday en las dos pantallas, tablet
// no local con --lan importando el .xlsx del Cuerpo, e incidente abierto con el modo sombra apagado.

import { readFileSync } from 'node:fs';
import { networkInterfaces } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { entrar, espiarAudio, expect, puertoLibre, ServidorDemo, sonidos, test } from './servidor';

const RAIZ = path.resolve(fileURLToPath(new URL('../..', import.meta.url)));
const MAYDAY_HZ = 880;

/** Una IPv4 de la máquina distinta de 127.0.0.1: el servidor la ve como un cliente no local. */
function ipNoLocal(): string | null {
  for (const lista of Object.values(networkInterfaces())) {
    for (const i of lista ?? []) if (i.family === 'IPv4' && !i.internal) return i.address;
  }
  return null;
}

test('test_d119_contadores_visibles_a_800x1280', async ({ page, demo }) => {
  await page.setViewportSize({ width: 800, height: 1280 });
  await entrar(page, demo.url);
  for (const id of ['contador-ok', 'contador-alerta', 'contador-mayday', 'contador-sin-equipo']) {
    const c = page.getByTestId(id);
    if (id === 'contador-sin-equipo' && (await c.count()) === 0) continue; // solo con personal sin wearable
    await expect(c).toBeVisible();
  }
  // Compactos: el número sin la etiqueta, que queda para lectores de pantalla.
  await expect(page.getByTestId('contador-ok')).toHaveAttribute('aria-label', /\d+ OK/);
  expect(await page.getByTestId('contador-ok').innerText()).toMatch(/^\d+$/);
  const barra = await page.getByTestId('barra-superior').boundingBox();
  const mayday = await page.getByTestId('contador-mayday').boundingBox();
  expect(mayday && barra && mayday.x + mayday.width <= barra.x + barra.width).toBe(true);
  await page.screenshot({ path: 'test-results/capturas/p9c/barra-800x1280.png', clip: { x: 0, y: 0, width: 800, height: 120 } });
});

test('test_c042_d100_mayday_suena_en_las_dos_pantallas', async ({ page, context, demo }) => {
  await espiarAudio(page);
  await entrar(page, demo.url, 'ci');
  await expect.poll(() => sonidos(page, MAYDAY_HZ), { timeout: 3_000 }).toBeGreaterThanOrEqual(1);

  const page2 = await context.newPage();
  await espiarAudio(page2);
  await page2.goto(`${demo.url}/?pantalla=secundaria`);
  await page2.getByTestId('perfil-ayudante_general').click();
  await expect(page2.getByTestId('pantalla-secundaria')).toBeVisible();
  await expect.poll(() => sonidos(page2, MAYDAY_HZ), { timeout: 3_000 }).toBeGreaterThanOrEqual(1);
  // Las dos siguen sonando con el ciclo del beep mientras el mayday esté activo.
  const antes = [await sonidos(page, MAYDAY_HZ), await sonidos(page2, MAYDAY_HZ)];
  await expect.poll(() => sonidos(page, MAYDAY_HZ), { timeout: 15_000 }).toBeGreaterThan(antes[0]);
  await expect.poll(() => sonidos(page2, MAYDAY_HZ), { timeout: 15_000 }).toBeGreaterThan(antes[1]);
});

test('test_c040_c042_tablet_no_local_importa_el_xlsx_con_token', async ({ page }) => {
  const ip = ipNoLocal();
  test.skip(ip === null, 'la máquina no tiene una IPv4 de red');
  const s = new ServidorDemo(await puertoLibre(), undefined, true);
  await s.arrancar();
  try {
    const token = (await (await fetch(`${s.url}/api/version`)).json()).token_pm as string;
    const remota = `http://${ip}:${s.puerto}`;
    // Desde la red, /api/version no entrega el token: la tablet lo trae del QR (?token_pm=).
    expect(((await (await fetch(`${remota}/api/version`)).json()) as Record<string, unknown>).token_pm).toBeUndefined();
    expect((await fetch(`${remota}/api/estado`)).status).toBe(401);

    await page.goto(`${remota}/?token_pm=${encodeURIComponent(token)}`);
    await page.getByTestId('perfil-ci').click();
    await expect(page.getByTestId('fila-bombero').first()).toBeVisible();

    const xlsx = readFileSync(path.join(RAIZ, 'config', 'ejemplos', 'cbp_penaflor.xlsx'));
    await page.getByTestId('boton-cuerpo').click();
    await page.getByTestId('input-cuerpo-xlsx').setInputFiles({ name: 'cbp_penaflor.xlsx', mimeType: 'application/octet-stream', buffer: xlsx });
    await expect(page.getByTestId('resultado-dry-run')).toBeVisible();

    // Se rota el token desde el laptop: la tablet queda con uno viejo y el error se explica.
    const rot = await fetch(`${s.url}/api/token-pm/rotar`, { method: 'POST', headers: { 'X-Perfil': 'ci', 'X-Token-PM': token } });
    expect(rot.status).toBe(200);
    await page.getByTestId('input-cuerpo-xlsx').setInputFiles({ name: 'otra.xlsx', mimeType: 'application/octet-stream', buffer: xlsx });
    await expect(page.getByTestId('modal-cuerpo')).toContainText('Empareja este dispositivo');
    await expect(page.getByTestId('resultado-dry-run')).toHaveCount(0);
  } finally {
    await s.detener();
    await s.limpiar();
  }
});

test('test_c042_d107_incidente_con_modo_sombra_apagado', async ({ page }) => {
  const s = new ServidorDemo(await puertoLibre(), undefined, false, false);
  await s.arrancar();
  try {
    await page.goto(s.url);
    await page.getByTestId('perfil-ayudante_general').click();
    await page.getByLabel('Nombre / Sector del incidente').fill('Salida real · Sector norte');
    await page.getByLabel('Alerta de rotación (T_zona)').selectOption('180');
    await page.getByTestId('modo-sombra-check').uncheck();
    await page.getByTestId('abrir-incidente').click();
    await expect(page.getByTestId('incidente-abierto')).toContainText('Salida real · Sector norte');
    await expect(page.getByTestId('incidente-abierto').getByTestId('modo-sombra')).toHaveCount(0);
    await page.getByTestId('iniciar-operativa').click();
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
    await expect(page.getByTestId('modo-sombra')).toHaveCount(0);

    // Queda registrado quién lo fijó (D107) y las exportaciones dicen "Modo sombra: No".
    const bit = (await (await fetch(`${s.url}/api/bitacora`)).json()) as { tipo: string; perfil: string; detalle: Record<string, unknown> }[];
    const apertura = bit.find((e) => e.tipo === 'incidente_abierto');
    expect(apertura?.perfil).toBe('ayudante_general');
    expect(apertura?.detalle.modo_sombra).toBe(false);
    const inc = (await (await fetch(`${s.url}/api/estado`)).json()).entidades.incidente;
    expect((await fetch(`${s.url}/api/incidentes/${inc.id}/cerrar`, { method: 'POST', headers: { 'X-Perfil': 'ci' } })).ok).toBe(true);
    for (const f of ['sci211', 'sci204', 'registro', 'despliegues']) {
      const csv = await (await fetch(`${s.url}/api/export/${f}.csv?incidente_id=${inc.id}`)).text();
      expect(csv, f).toMatch(/Modo sombra[";,]+No/);
    }
  } finally {
    await s.detener();
    await s.limpiar();
  }
});
