// Enlace previo SIN --demo (SW-UI-07, A4, A22, D32, D68): contra el servidor de playwright.config.ts,
// con una BD de prueba en la que scripts/sembrar_equipos.py registró wearables ficticios (LB-01 a
// LB-05, sin node_id). No hay fuente de eventos hasta P8, así que ningún equipo reporta.
// Es una sola prueba porque abre el incidente del servidor compartido.

import { expect, test } from '@playwright/test';

test('test_sw_ui_07_abrir_incidente_y_enlazar_sin_demo', async ({ page, request }) => {
  // El servidor es compartido: si una corrida anterior dejó un incidente abierto, se cierra
  // (sin maydays ni cuadrillas desplegadas en este flujo, se cierra sin aviso).
  const previo = (await (await request.get('/api/estado')).json()).entidades.incidente;
  if (previo) {
    const r = await request.post(`/api/incidentes/${previo.id}/cerrar`, { headers: { 'X-Perfil': 'ci' } });
    expect(r.ok()).toBe(true);
  }

  await page.goto('/');
  await expect(page.getByTestId('estado-servidor')).toContainText('Sin incidente abierto');
  await page.getByTestId('perfil-ci').click();

  // A4: sin incidente abierto, el perfil lleva al enlace previo.
  await expect(page.getByTestId('pantalla-enlace')).toBeVisible();
  await expect(page.getByTestId('enlace-codigo')).toBeDisabled();
  await expect(page.getByText('Sin enlace con el gateway (sin fuente de datos)')).toBeVisible();

  // 1. Abrir el incidente: T_zona sin valor por defecto; el modo sombra viene marcado (A3).
  await page.getByLabel('Nombre / Sector del incidente').fill('Entrenamiento · Cancha de prueba');
  await page.getByLabel('Tipo').selectOption('entrenamiento');
  await expect(page.getByTestId('abrir-incidente')).toBeDisabled();
  await page.getByLabel('Alerta de rotación (T_zona)').selectOption('180');
  await expect(page.getByTestId('modo-sombra-check')).toBeChecked();
  await page.getByTestId('abrir-incidente').click();
  const abierto = page.getByTestId('incidente-abierto');
  await expect(abierto).toContainText('Entrenamiento · Cancha de prueba');
  await expect(abierto).toContainText('3 h (180 min)');
  await expect(abierto.getByTestId('modo-sombra')).toBeVisible();

  // 2. Un código que no está registrado no se enlaza.
  await page.getByTestId('enlace-codigo').fill('LB-99');
  await page.getByTestId('enlace-nombre').fill('Bombero Prueba');
  await page.getByTestId('enlazar').click();
  await expect(page.getByTestId('toast').filter({ hasText: 'LB-99 no está registrado' })).toBeVisible();

  // Enlazar LB-01: avisa sin impedirlo (D32). Sin fuente nunca reporta (D54) ni informa la clave.
  await page.getByTestId('enlace-codigo').fill('lb-01');
  await page.getByTestId('enlace-nombre').fill('Bombero Uno');
  await page.getByTestId('enlazar').click();
  const fila = page.locator('[data-testid="enlazado"][data-equipo="LB-01"]');
  await expect(fila).toContainText('Bombero Uno');
  await expect(fila.locator('[data-aviso="sin_reporte"]')).toContainText('Sin reporte: aún no envía paquetes');
  await expect(fila.locator('[data-aviso="clave_gateway_sin_informar"]')).toBeVisible();
  await expect(page.getByTestId('aviso-equipos')).toBeVisible();

  // D68: reasignar un equipo ya enlazado exige confirmación.
  await page.getByTestId('enlace-codigo').fill('LB-01');
  await page.getByTestId('enlace-nombre').fill('Bombero Dos');
  await page.getByTestId('enlazar').click();
  await expect(page.getByTestId('confirmar-reasignar')).toContainText('LB-01 está enlazado con Bombero Uno');
  await page.getByTestId('reasignar').click();
  await expect(page.getByTestId('confirmar-reasignar')).toHaveCount(0);
  await expect(fila).toContainText('Bombero Dos');
  await expect(page.getByTestId('lista-enlazados')).not.toContainText('Bombero Uno');

  // Iniciar la vista operativa con un solo equipo enlazado (no exige N_bomberos).
  await page.getByTestId('iniciar-operativa').click();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('modo-sombra')).toBeVisible();
  await expect(page.getByTestId('nombre-incidente')).toHaveText('Entrenamiento · Cancha de prueba');
  const filas = page.getByTestId('fila-bombero');
  await expect(filas).toHaveCount(1);
  await expect(filas).toContainText('Bombero Dos');
  await expect(filas).toHaveAttribute('data-estado', 'sin_reporte');
  await expect(page.getByTestId('contador-alerta')).toHaveText('1 en alerta');
  await expect(page.getByTestId('datos-simulados')).toHaveCount(0); // sin --demo

  // Cada acción quedó en la bitácora con hora y perfil (SIS-CON-09, SW-ASG-04).
  const bitacora = await (await request.get('/api/bitacora')).json();
  const tipos = bitacora.map((e: { tipo: string }) => e.tipo);
  expect(tipos).toEqual(['incidente_abierto', 'asignacion_abierta', 'asignacion_cerrada', 'asignacion_abierta']);
  for (const e of bitacora) {
    expect(e.perfil).toBe('ci');
    expect(e.ts).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$/);
  }
});
