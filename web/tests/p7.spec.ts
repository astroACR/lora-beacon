// P7: Vista técnica RF (PanelRF / A16, A17, A23, D64), clima manual (A15), posición manual de
// PM y repetidores (D46, D76, D86, Q11), cierre de incidente (A27, D49, D59), 4 CSV con BOM/UTM
// (A12, A13, D58) y reproducción histórica desde evento.ts_rx (A21, SW-DAT-04).

import { readFileSync } from 'node:fs';
import type { Download, Page } from '@playwright/test';
import { entrar, expect, test } from './servidor';

async function sinDesplazamiento(page: Page, ancho: number, alto: number): Promise<void> {
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  const lista = await page.getByTestId('lista-personal').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
  expect(lista.alto).toBeLessThanOrEqual(lista.visible);
  const doc = await page.evaluate(() => ({ alto: document.documentElement.scrollHeight, ancho: document.documentElement.scrollWidth }));
  expect(doc.alto).toBeLessThanOrEqual(alto);
  expect(doc.ancho).toBeLessThanOrEqual(ancho);
}

async function leerDescarga(download: Download): Promise<Buffer> {
  const ruta = await download.path();
  expect(ruta).toBeTruthy();
  return readFileSync(ruta!);
}

test('test_sw_ui_03_a16_a17_a23_d64_vista_rf_y_cero_peticiones_externas', async ({ page, demo }) => {
  const externas: string[] = [];
  const errores: string[] = [];
  page.on('request', (r) => {
    const u = r.url();
    if (!u.startsWith(demo.url) && !u.startsWith('blob:') && !u.startsWith('data:')) externas.push(u);
  });
  page.on('pageerror', (e) => errores.push(e.message));
  page.on('console', (m) => {
    if (m.type() === 'error') errores.push(m.text());
  });

  // SW-UI-03: Operador de RF abre directo en Vista Técnica RF.
  await entrar(page, demo.url, 'operador_rf');
  await expect(page.getByTestId('pantalla-rf')).toBeVisible();
  await expect(page.getByTestId('panel-rf')).toBeVisible();

  // A16: channel_utilization y air_util_tx vs U_canal (25%).
  await expect(page.getByTestId('rf-uso-canal')).toContainText('25%');
  await expect(page.getByTestId('rf-canal-valor')).toContainText('%');
  await expect(page.getByTestId('rf-uso-canal')).toContainText('air_util_tx:');

  // A17 & D64: tarjetas de gateway/PM y repetidores + tabla con modo y primera recepción.
  await expect(page.getByTestId('rf-card-gateway')).toContainText('GW-01');
  await expect(page.getByTestId('rf-card-repetidor')).toHaveCount(2);
  await expect(page.getByTestId('rf-fila-nodo')).toHaveCount(23); // 20 bomberos + 3 infra
  await expect(page.getByTestId('rf-fila-nodo').first().getByTestId('rf-modo')).not.toHaveText('—');
  await expect(page.getByTestId('rf-fila-nodo').first().getByTestId('rf-primer-contacto')).toHaveText(/^\d{2}:\d{2}:\d{2}$/);

  // Capturas 1280x800 en claro y oscuro.
  await page.screenshot({ path: 'test-results/capturas/p7/rf-claro.png' });
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.screenshot({ path: 'test-results/capturas/p7/rf-oscuro.png' });
  await page.getByTestId('cambiar-tema').click();

  // Volver a operativa y comprobar que no se rompió el invariante de 20 bomberos sin scroll.
  await page.getByTestId('nav-mapa').click();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await sinDesplazamiento(page, 1280, 800);
  await page.setViewportSize({ width: 1180, height: 820 });
  await sinDesplazamiento(page, 1180, 820);

  expect(externas).toEqual([]);
  expect(errores).toEqual([]);
});

test('test_sw_ui_11_a15_clima_manual', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ci');
  await expect(page.getByTestId('clima-pill')).toContainText('+ Clima PM');
  await page.getByTestId('clima-pill').click();

  const modal = page.getByTestId('modal-clima');
  await expect(modal).toBeVisible();
  await modal.getByTestId('clima-temp').fill('28.5');
  await modal.getByTestId('clima-humedad').fill('24');
  await modal.getByTestId('clima-viento').fill('18');
  await modal.getByTestId('clima-dir').selectOption('SO');
  await modal.getByTestId('clima-hora').fill('14:30');
  await modal.getByTestId('clima-obs').fill('Estación portátil PM');
  await modal.getByTestId('guardar-clima').click();
  await expect(modal).toHaveCount(0);

  await expect(page.getByTestId('clima-pill')).toContainText('28.5 °C · HR 24% · Viento 18 km/h SO · 14:30');

  // También visible en Vista Técnica RF.
  await page.getByTestId('nav-rf').click();
  await expect(page.getByTestId('rf-clima')).toContainText('28.5 °C');
  await expect(page.getByTestId('rf-clima')).toContainText('Estación portátil PM');

  const reg = (await demo.bitacora()).filter((e) => e.tipo === 'clima_actualizado');
  expect(reg).toHaveLength(1);
  expect(reg[0].perfil).toBe('ci');
});

test('test_d86_d46_pm_y_repetidor_edicion_y_reversion', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ci');

  // D86: tocar el ícono del PM abre el diálogo único del PM.
  await page.locator('[data-marcador="infra:GW-01"]').click();
  let modalPm = page.getByTestId('modal-pm');
  await expect(modalPm).toBeVisible();
  await expect(modalPm.getByTestId('pm-fuente-actual')).toContainText('GNSS del gateway');

  // Q11: interacción "Marcar punto en el mapa" -> clic en mapa -> vuelve con coordenadas cargadas.
  await modalPm.getByTestId('pm-marcar-mapa').click();
  await expect(page.getByTestId('aviso-seleccion-mapa')).toBeVisible();
  const caja = (await page.getByTestId('capa-seleccion-mapa').boundingBox())!;
  await page.mouse.click(caja.x + caja.width * 0.4, caja.y + caja.height * 0.4);
  modalPm = page.getByTestId('modal-pm');
  await expect(modalPm).toBeVisible();
  await modalPm.getByTestId('pm-este').fill('326800');
  await modalPm.getByTestId('pm-norte').fill('6286200');
  await modalPm.getByTestId('pm-guardar').click();
  await expect(modalPm).toHaveCount(0);

  let ent = await demo.entidades();
  expect((ent.pm as Record<string, unknown>).fuente).toBe('manual');

  // Volver al GNSS del gateway desde el mismo diálogo.
  await page.locator('[data-marcador="infra:GW-01"]').click();
  modalPm = page.getByTestId('modal-pm');
  await expect(modalPm.getByTestId('pm-fuente-actual')).toContainText('Manual');
  await modalPm.getByTestId('pm-volver-gateway').click();
  await expect(modalPm).toHaveCount(0);

  ent = await demo.entidades();
  expect((ent.pm as Record<string, unknown>).fuente).toBe('gateway_gnss');

  // D46: repetidor manual y vuelta a GNSS. El repetidor queda a ~35 m del PM y otro marcador puede
  // taparlo según la escena simulada: el clic va directo a su marcador.
  await page.locator('[data-marcador="infra:REP-01"]').dispatchEvent('click');
  await page.getByTestId('tarjeta-inspeccion').getByTestId('editar-posicion-infra').click();
  const modalInfra = page.getByTestId('modal-infra-pos');
  await expect(modalInfra).toBeVisible();
  await modalInfra.getByTestId('infra-este').fill('327000');
  await modalInfra.getByTestId('infra-norte').fill('6286500');
  await modalInfra.getByTestId('infra-guardar').click();
  await expect(modalInfra).toHaveCount(0);

  ent = await demo.entidades();
  expect((ent['infra:REP-01'] as Record<string, unknown>).posicion_fuente).toBe('manual');

  const bit = await demo.bitacora();
  expect(bit.filter((e) => e.tipo === 'pm_posicion_cambiada')).toHaveLength(2);
  expect(bit.filter((e) => e.tipo === 'infra_posicion_cambiada')).toHaveLength(1);
});

test('test_a27_d49_d59_a13_a21_cierre_exportaciones_csv_y_reproduccion', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ci');

  // A27 / D49: con mayday abierto, "Cerrar incidente" está deshabilitado con el motivo visible.
  const btnCerrar = page.getByTestId('cerrar-incidente');
  await expect(btnCerrar).toBeDisabled();
  await expect(page.getByTestId('motivo-cierre-bloqueado')).toBeVisible();
  await expect(page.getByTestId('motivo-cierre-bloqueado')).toContainText('mayday sin cerrar');

  // Cerrar el mayday de J. Soto con "Confirmado por".
  await page.getByTestId('cerrar-mayday').click();
  await page.getByTestId('confirmado-radiofrecuencia').check();
  await page.getByTestId('emergencia-superada').click();
  await expect(page.getByTestId('banner-mayday')).toHaveCount(0);
  await expect(btnCerrar).toBeEnabled();

  // Abrir cierre -> D59 avisa de cuadrillas desplegadas -> confirmar repliegue y cierre.
  await btnCerrar.click();
  const modal = page.getByTestId('modal-cerrar-incidente');
  await expect(modal).toBeVisible();
  await modal.getByTestId('confirmar-cerrar-incidente').click();
  await expect(modal.getByTestId('aviso-cuadrillas-desplegadas')).toBeVisible();
  await modal.getByTestId('confirmar-cierre-desplegadas').click();

  // Pantalla de incidente cerrado (Closed.svelte).
  await expect(page.getByTestId('pantalla-cerrado')).toBeVisible();
  await expect(page.getByTestId('preview-sci211')).toContainText('P. Rojas');
  await expect(page.getByTestId('preview-sci204')).toContainText('C1');
  await page.screenshot({ path: 'test-results/capturas/p7/cerrado-claro.png' });
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.screenshot({ path: 'test-results/capturas/p7/cerrado-oscuro.png' });
  await page.getByTestId('cambiar-tema').click();

  // Descargar los 4 CSV y comprobar BOM UTF-8, acentos, UTM WGS-84 y marca provisoria CONAFOR.
  for (const [id, debeTener] of [
    ['export-sci211', ['PROVISORIO', 'CONAFOR', '19H', 'Sepúlveda']],
    ['export-sci204', ['PROVISORIO', 'CONAFOR', 'Línea de contención norte']],
    ['export-registro', ['19H', 'Sepúlveda']],
    ['export-despliegues', ['C2', 'Liquidación quebrada este']],
  ] as const) {
    const [dl] = await Promise.all([page.waitForEvent('download'), page.getByTestId(id).click()]);
    const buf = await leerDescarga(dl);
    expect(buf[0], id).toBe(0xef);
    expect(buf[1], id).toBe(0xbb);
    expect(buf[2], id).toBe(0xbf);
    const txt = buf.toString('utf8');
    for (const s of debeTener) expect(txt, `${id} falta ${s}`).toContain(s);
  }

  // A21 / SW-DAT-04: reproducción histórica real desde evento.ts_rx.
  await expect(page.getByTestId('panel-reproduccion')).toBeVisible();
  const slider = page.getByTestId('repro-slider');
  const horaFin = await page.getByTestId('repro-hora').textContent();
  expect(horaFin).toMatch(/^\d{2}:\d{2}:\d{2}$/);
  await slider.fill('0');
  await slider.dispatchEvent('input');
  const horaInicio = await page.getByTestId('repro-hora').textContent();
  expect(horaInicio).not.toBe(horaFin);

  await page.getByTestId('repro-play').click();
  await expect.poll(async () => await page.getByTestId('repro-hora').textContent()).not.toBe(horaInicio);
  await page.getByTestId('repro-play').click();
});
