// Enlace previo SIN --demo (SW-UI-07, A4, A22, D32, D68): contra el servidor de playwright.config.ts,
// con una BD de prueba en la que scripts/sembrar_equipos.py registró wearables ficticios (LB-01 a
// LB-05, sin node_id). No hay fuente de eventos hasta P8, así que ningún equipo reporta.
// Es una sola prueba porque abre el incidente del servidor compartido.

import { expect, test } from '@playwright/test';

test('test_sw_ui_07_abrir_incidente_y_enlazar_sin_demo', async ({ page, request }) => {
  // El servidor es compartido: si una corrida anterior dejó un incidente abierto, se cierra.
  const previo = (await (await request.get('/api/estado')).json()).entidades.incidente;
  if (previo) {
    const r = await request.post(`/api/incidentes/${previo.id}/cerrar`, { headers: { 'X-Perfil': 'ci' } });
    expect(r.ok()).toBe(true);
  }

  await page.goto('/');
  await expect(page.getByTestId('estado-servidor')).toContainText('Sin incidente abierto');
  await page.getByTestId('perfil-ci').click();

  // D90: sin incidente abierto, el perfil lleva a Apertura de Incidente sin enlaces obligatorios.
  await expect(page.getByTestId('pantalla-enlace')).toBeVisible();
  await expect(page.getByText('Sin enlace con el gateway (sin fuente de datos)')).toBeVisible();
  await expect(page.getByTestId('resumen-beacons-conteo')).toContainText('0 detectados');

  // 1. Abrir el incidente: T_zona sin valor por defecto; modo_sombra según configuración (D97).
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

  // 2. Un equipo no registrado (LB-99) se rechaza en /api/enlaces (404), mientras LB-01..LB-02 funcionan.
  const r99 = await request.post('/api/enlaces', {
    headers: { 'X-Perfil': 'ci' },
    data: { dispositivo_id: 'LB-99', nombre: 'Bombero Prueba' },
  });
  expect(r99.status()).toBe(404);

  const r01 = await request.post('/api/enlaces', {
    headers: { 'X-Perfil': 'ci' },
    data: { dispositivo_id: 'LB-01', nombre: 'Bombero Uno' },
  });
  expect(r01.ok()).toBe(true);

  const r02 = await request.post('/api/enlaces', {
    headers: { 'X-Perfil': 'ci' },
    data: { dispositivo_id: 'LB-01', nombre: 'Bombero Dos', reasignar: true },
  });
  expect(r02.ok()).toBe(true);

  const rCamb = await request.post('/api/enlaces/LB-01/cambiar', {
    headers: { 'X-Perfil': 'ci' },
    data: { nuevo_dispositivo_id: 'LB-02' },
  });
  expect(rCamb.ok()).toBe(true);

  // Iniciar la vista operativa con un equipo enlazado (0 enlaces obligatorios en D90).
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
  await expect(page.getByTestId('barra-simulador')).toHaveCount(0); // A18: solo con --demo
  await expect(page.getByTestId('aviso-sin-gateway')).toContainText('Sin fuente de datos');
  expect([404, 405]).toContain((await request.post('/api/demo/nodo-tardio')).status());

  // Cada acción quedó en la bitácora con hora y perfil (SIS-CON-09, SW-ASG-04).
  const bitacora = await (await request.get('/api/bitacora')).json();
  const tipos = bitacora.map((e: { tipo: string }) => e.tipo);
  expect(tipos).toEqual([
    'incidente_abierto',
    'asignacion_abierta',
    'asignacion_cerrada',
    'asignacion_abierta',
    'equipo_cambiado',
  ]);
  for (const e of bitacora) {
    expect(e.perfil).toBe('ci');
    expect(e.ts).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$/);
  }
});
