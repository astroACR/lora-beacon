// Vista operativa (P4) contra el servidor real en modo demo: el escenario de la maqueta con
// 20 bomberos (DATOS SIMULADOS). Cada prueba tiene su propio servidor (tests/servidor.ts).

import { entrar, expect, test } from './servidor';

// D34: lienzo de 1280 × 800, revisado en 1180 × 820.
for (const [ancho, alto] of [
  [1280, 800],
  [1180, 820],
] as const) {
  test(`test_sis_ui_01_20_bomberos_lista_independiente_${ancho}x${alto}`, async ({ page, demo }) => {
    const externas: string[] = [];
    page.on('request', (r) => {
      if (!r.url().startsWith(demo.url)) externas.push(r.url());
    });
    await page.setViewportSize({ width: ancho, height: alto });
    await entrar(page, demo.url);
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();

    const filas = page.getByTestId('fila-bombero');
    await expect(filas).toHaveCount(20);

    // La lista se desplaza independientemente bajo Alarmas; la página no.
    const lista = await page.getByTestId('lista-personal').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
    expect(lista.alto).toBeGreaterThan(lista.visible);
    expect(lista.visible).toBeGreaterThan(0);
    const doc = await page.evaluate(() => ({
      alto: document.documentElement.scrollHeight,
      ancho: document.documentElement.scrollWidth,
    }));
    expect(doc.alto).toBeLessThanOrEqual(alto);
    expect(doc.ancho).toBeLessThanOrEqual(ancho);

    await page.getByTestId('lista-personal').evaluate((e) => (e.scrollTop = 0));
    await filas.last().scrollIntoViewIfNeeded();
    expect(await page.getByTestId('lista-personal').evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
    const listaBox = (await page.getByTestId('lista-personal').boundingBox())!;
    const ultimaFila = (await filas.last().boundingBox())!;
    expect(ultimaFila.y + ultimaFila.height).toBeLessThanOrEqual(listaBox.y + listaBox.height);
    await page.getByTestId('lista-personal').evaluate((e) => (e.scrollTop = 0));

    // Capturas para comparar con la maqueta (claro y oscuro).
    await page.screenshot({ path: `test-results/capturas/operativa-${ancho}x${alto}-claro.png` });
    await page.getByTestId('cambiar-tema').click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await page.screenshot({ path: `test-results/capturas/operativa-${ancho}x${alto}-oscuro.png` });

    // SIS-INT-01: también el SSE y la API salen del origen local.
    expect(externas).toEqual([]);
  });
}

test('test_d87_alarmas_arriba_del_personal_sin_cubrir_el_mapa', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const panel = page.getByTestId('panel-alarmas');
  const personal = page.getByTestId('lista-personal');
  const mapa = page.getByTestId('mapa');
  for (const [ancho, alto] of [
    [1280, 800],
    [1180, 820],
  ] as const) {
    await page.setViewportSize({ width: ancho, height: alto });
    await expect(panel).toBeVisible();
    await expect(panel.getByRole('heading', { name: 'Alarmas' })).toBeVisible();
    await expect(panel.getByTestId('banner-mayday')).toHaveCount(1);
    await expect(panel.getByTestId('banner-mayday').getByTestId('reconocer')).toBeVisible();
    await expect(panel.getByTestId('alerta-personal').filter({ hasText: 'V. Morales' })).toContainText('Inmóvil');
    await expect(panel.getByTestId('alerta-personal').filter({ hasText: 'C. Vera' })).toContainText('Batería baja');
    await expect(panel.getByTestId('alerta-personal').filter({ hasText: 'N. Silva' })).toContainText('Sin reporte');
    await expect(panel.getByTestId('alerta-personal').filter({ hasText: 'Rotar' })).toHaveCount(5);
    await expect(page.getByTestId('contador-mayday')).toHaveText('1 mayday');

    const panelBox = (await panel.boundingBox())!;
    const personalBox = (await personal.boundingBox())!;
    const mapaBox = (await mapa.boundingBox())!;
    const columnaBox = (await page.getByTestId('columna-personal').boundingBox())!;
    expect(mapaBox.x + mapaBox.width).toBeLessThanOrEqual(panelBox.x);
    expect(Math.abs(panelBox.x - personalBox.x)).toBeLessThanOrEqual(1);
    expect(panelBox.y + panelBox.height).toBeLessThanOrEqual(personalBox.y);
    expect(panelBox.height).toBeLessThanOrEqual(columnaBox.height * 0.6 + 1);
    const alertas = await page.getByTestId('lista-alertas').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
    expect(alertas.alto).toBeGreaterThan(alertas.visible);
    expect(mapaBox.width).toBeGreaterThan(600);
    expect(mapaBox.height).toBeGreaterThan(500);
    const doc = await page.evaluate(() => ({
      alto: document.documentElement.scrollHeight,
      ancho: document.documentElement.scrollWidth,
    }));
    expect(doc.alto).toBeLessThanOrEqual(alto);
    expect(doc.ancho).toBeLessThanOrEqual(ancho);
  }
});

test('test_d87_oculta_alarmas_cuando_no_hay_alertas', async ({ page, demo }) => {
  await page.addInitScript(() => {
    class EventSourceSinEventos extends EventTarget {
      static readonly CLOSED = 2;
      readonly readyState = 1;
      constructor(readonly url: string) {
        super();
      }
      close(): void {}
    }
    Object.defineProperty(window, 'EventSource', { value: EventSourceSinEventos });
  });
  await page.route('**/api/estado', async (route) => {
    const response = await route.fetch();
    const estado = await response.json() as {
      entidades: Record<string, { tipo?: string; [clave: string]: unknown }>;
    };
    estado.entidades = Object.fromEntries(
      Object.entries(estado.entidades)
        .filter(([, entidad]) => entidad.tipo === 'incidente' || entidad.tipo === 'cuadrilla' || entidad.tipo === 'bombero')
        .map(([clave, entidad]) => [
          clave,
          entidad.tipo === 'bombero'
            ? { ...entidad, estado: 'ok', insignias: [], alerta_t_zona: false }
            : entidad,
        ]),
    );
    await route.fulfill({ response, body: JSON.stringify(estado) });
  });
  await entrar(page, demo.url);
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('panel-alarmas')).toHaveCount(0);
  await expect(page.getByTestId('mapa')).toBeVisible();
});

test('test_sis_seg_01_a2_modo_sombra_visible_en_cualquier_ancho', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  for (const ancho of [360, 640, 768, 1024, 1180, 1280, 1920]) {
    await page.setViewportSize({ width: ancho, height: 800 });
    const aviso = page.getByTestId('modo-sombra');
    await expect(aviso, `ancho ${ancho}`).toBeVisible();
    await expect(aviso).toHaveText('MODO SOMBRA');
    const c = (await aviso.boundingBox())!;
    expect(c.x, `ancho ${ancho}`).toBeGreaterThanOrEqual(0);
    expect(c.x + c.width, `ancho ${ancho}`).toBeLessThanOrEqual(ancho);
    expect(c.y + c.height).toBeLessThanOrEqual(56);
  }
});

test('test_sw_ui_09_parpadeo_maximo_3_destellos_por_segundo', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const banner = page.getByTestId('banner-mayday');
  await expect(banner).toHaveCount(1);
  await expect(banner).toHaveAttribute('data-estado', 'activa');
  await expect(banner).toHaveClass(/mayday-blink/);

  // Cada animación de la página es un destello por ciclo: ≤ 3 destellos/s exige ciclos ≥ 333 ms.
  const animaciones = await page.evaluate(() =>
    document.getAnimations().map((a) => ({
      nombre: (a as CSSAnimation).animationName,
      ms: Number(a.effect?.getTiming().duration),
    })),
  );
  expect(animaciones.map((a) => a.nombre)).toContain('mayday-pulse');
  for (const a of animaciones) expect(1000 / a.ms, a.nombre).toBeLessThanOrEqual(3);
  expect(animaciones.find((a) => a.nombre === 'mayday-pulse')!.ms).toBe(650); // valor de la maqueta
});

test('test_d66_d75_a29_contadores_de_la_barra', async ({ page, demo }) => {
  await entrar(page, demo.url);
  // Escenario de la maqueta: J. Soto en mayday (suma a "en alerta", D75); V. Morales inmóvil,
  // N. Silva sin reporte y C. Vera con batería baja; C3 pasó T_zona, que no cuenta como "en alerta".
  await expect(page.getByTestId('contador-ok')).toHaveText('16 OK');
  await expect(page.getByTestId('contador-alerta')).toHaveText('4 en alerta');
  await expect(page.getByTestId('contador-mayday')).toHaveText('1 mayday');
  await expect(page.locator('[data-alerta-t-zona="true"]')).toHaveCount(5);

  // El mayday de un nodo no identificado no tiene bombero, pero cuenta como alarma sin cerrar.
  await demo.demo('no-identificado/mayday');
  await expect(page.getByTestId('contador-mayday')).toHaveText('2 mayday');
  await expect(page.getByTestId('contador-ok')).toHaveText('16 OK');
  await expect(page.getByTestId('contador-alerta')).toHaveText('4 en alerta');

  // D75: los contadores no filtran la lista.
  await page.getByTestId('contador-alerta').click({ force: true });
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);

  // Un mayday reconocido sigue sin cerrar: sigue contando.
  const soto = await demo.alarmaDe('J. Soto');
  expect((await demo.accion(`alarmas/${soto}/reconocer`)).ok).toBe(true);
  await expect(page.locator(`[data-alarma="${soto}"]`)).toHaveAttribute('data-estado', 'reconocida');
  await expect(page.getByTestId('contador-mayday')).toHaveText('2 mayday');
});

test('test_d44_d65_banners_apilados_por_grupo_y_antiguedad', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const banners = page.getByTestId('banner-mayday');
  const orden = async () =>
    banners.evaluateAll((es) => es.map((e) => `${e.querySelector('[data-testid="banner-titulo"]')!.textContent!.split(' · ')[0]}:${e.getAttribute('data-estado')}`));

  // Dos maydays activos: el más antiguo arriba.
  await demo.demo('mayday/LB-02');
  await expect(banners).toHaveCount(2);
  expect(await orden()).toEqual(['J. Soto:activa', 'M. Díaz:activa']);

  // Reconocer no cierra: J. Soto pasa al grupo de los reconocidos, bajo los activos.
  const soto = await demo.alarmaDe('J. Soto');
  expect((await demo.accion(`alarmas/${soto}/reconocer`)).ok).toBe(true);
  await expect.poll(orden).toEqual(['M. Díaz:activa', 'J. Soto:reconocida']);

  // Un mayday cancelado por el bombero va al final, con borde punteado y sin parpadeo.
  await demo.demo('mayday/LB-07');
  await expect(banners).toHaveCount(3);
  await demo.demo('cancelar/LB-07');
  await expect.poll(orden).toEqual(['M. Díaz:activa', 'J. Soto:reconocida', 'D. Castro:cancelada']);
  const cancelado = banners.nth(2);
  await expect(cancelado).toHaveClass(/border-dashed/);
  await expect(cancelado).not.toHaveClass(/mayday-blink/);
  await expect(cancelado).toContainText('Cancelado por el bombero');

  // Otro activo: dentro de su grupo, debajo del activo más antiguo.
  await demo.demo('mayday/LB-03');
  await expect.poll(orden).toEqual(['M. Díaz:activa', 'F. Muñoz:activa', 'J. Soto:reconocida', 'D. Castro:cancelada']);
  await expect(banners.nth(0)).toHaveClass(/mayday-blink/);
  await expect(banners.nth(2)).not.toHaveClass(/mayday-blink/);
  await page.screenshot({ path: 'test-results/capturas/banners-apilados.png' });
});

test('test_sis_con_02_banner_con_nombre_cuadrilla_y_posicion_utm', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const banner = page.getByTestId('banner-mayday');
  await expect(banner.getByTestId('banner-titulo')).toHaveText('J. Soto · C2 · Liquidación quebrada este');
  // Distancia y rumbo desde el PM, que es la posición del gateway: desde P6 el demo emite el GNSS de la
  // infraestructura (D46; decisión del autor del 02-12). La marca manual del PM llega en P7 (D76).
  await expect(banner).toContainText(/19H \d{6} E \d{7} N · \d+ m al [NSEO]{1,2} del PM · posición hace \d+ (s|min)/);
  await expect(banner).toContainText(/Más cercanos: D\. Castro \d+ m · /);
  // A7: Reconocer como principal y Cerrar mayday como secundaria (el flujo, en acciones.spec.ts).
  await expect(banner.getByRole('button', { name: 'Reconocer' })).toBeVisible();
  await expect(banner.getByRole('button', { name: 'Cerrar mayday' })).toBeVisible();
});

test('test_a25_d77_d87_no_identificado_en_alarmas_el_marcador_y_el_banner', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await demo.demo('no-identificado');
  const notif = page.getByTestId('notif-no-identificados');
  await expect(notif).toBeVisible();
  await expect(notif).toContainText('!0badcafe');
  // Sin posición todavía (sus primeros paquetes son latido y telemetría): no hay marcador.
  await expect(page.locator('[data-marcador^="no_identificado:"]')).toHaveCount(0);

  // Su mayday trae la última posición: banner "Equipo no identificado" y marcador en el mapa.
  await demo.demo('no-identificado/mayday');
  const banner = page.locator('[data-testid="banner-mayday"]', { hasText: 'Equipo no identificado' });
  await expect(banner.getByTestId('banner-titulo')).toHaveText('Equipo no identificado · !0badcafe');
  await expect(banner).toContainText(/19H \d{6} E \d{7} N/);
  const marcador = page.locator('[data-marcador^="no_identificado:"]');
  await expect(marcador).toHaveCount(1);
  // En mayday manda la forma del mayday; el "?" va en el rótulo.
  await expect(marcador).toHaveAttribute('data-forma', 'mayday');
  await expect(marcador).toContainText('? !0badcafe');
  // D87: el aviso está en Alarmas, encima del registro; la lista puede desplazarse de forma
  // independiente, sin que se desplace la página.
  await expect(page.getByTestId('panel-personal').getByTestId('no-identificados')).toBeVisible();
  await expect(page.getByTestId('lista-personal').getByTestId('no-identificados')).toHaveCount(0);
  const lista = await page.getByTestId('lista-personal').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
  expect(lista.alto).toBeLessThanOrEqual(lista.visible);

  // La resolución se realiza en Panel Personal
  await page.getByTestId('btn-notif-resolver-personal').click();
  await expect(page.getByTestId('panel-personal')).toBeVisible();
  const seccion = page.getByTestId('panel-personal').getByTestId('no-identificados');
  await expect(seccion).toBeVisible();
  await expect(seccion.getByTestId('fila-no-identificado')).toContainText('!0badcafe');
  expect(lista.alto).toBeGreaterThan(lista.visible);
  await page.getByTestId('fila-bombero').last().scrollIntoViewIfNeeded();
  expect(await page.getByTestId('lista-personal').evaluate((e) => e.scrollTop)).toBeGreaterThan(0);
  expect(await page.evaluate(() => document.documentElement.scrollTop)).toBe(0);
});

test('test_a8_a9_tarjeta_con_contacto_y_posicion_separados_y_t_zona', async ({ page, demo }) => {
  await entrar(page, demo.url);
  // A9: solo C3 pasó T_zona ("Rotar" en el encabezado y el reloj ámbar en sus 5 filas).
  await expect(page.locator('[data-testid="encabezado-cuadrilla"][data-rotar="true"]')).toHaveCount(1);
  await expect(page.locator('[data-testid="encabezado-cuadrilla"][data-rotar="true"]')).toContainText('Rotar');

  // A8: el último contacto y la antigüedad de la posición son datos separados.
  await page.getByTestId('fila-bombero').filter({ hasText: 'V. Morales' }).click();
  const tarjeta = page.getByTestId('tarjeta-inspeccion');
  await expect(tarjeta).toContainText('V. Morales (LB-11)');
  await expect(tarjeta.getByTestId('tarjeta-tiempos')).toContainText(/Último contacto: hace \d+ (s|min) · Posición: hace \d+ (s|min)/);
  await expect(tarjeta).toContainText('Inmóvil');
  await expect(page.locator('[data-marcador][data-forma="inmovil"]')).toHaveCount(1);
});

test('test_sis_int_04_a24_sin_conexion_con_el_servidor_y_recuperacion', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  await expect(page.getByTestId('aviso-sin-servidor')).toHaveCount(0);

  // Se apaga el servidor: aviso aparte del de SIS-INT-03 en ≤ 5 s y datos marcados como antiguos.
  const corte = Date.now();
  await demo.detener();
  await expect(page.getByTestId('aviso-sin-servidor')).toBeVisible({ timeout: 5_000 });
  expect(Date.now() - corte).toBeLessThanOrEqual(5_000);
  await expect(page.getByTestId('aviso-sin-servidor')).toContainText(/Sin conexión con el servidor · hace \d+ s/);
  await expect(page.getByTestId('panel-alarmas').getByTestId('alerta-sin-servidor')).toBeVisible();
  await expect(page.getByTestId('datos-antiguos')).toBeVisible();
  await expect(page.getByTestId('enlace-gateway')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20); // lo último que se supo sigue a la vista
  await page.screenshot({ path: 'test-results/capturas/sin-conexion-servidor.png' });

  // Vuelve el servidor (otra instancia): la interfaz se reconecta sola y trae el estado nuevo.
  await demo.arrancar();
  await expect(page.getByTestId('aviso-sin-servidor')).toHaveCount(0, { timeout: 15_000 });
  await expect(page.getByTestId('datos-antiguos')).toHaveCount(0);
  await expect(page.getByTestId('enlace-gateway')).toBeVisible();
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  // Lo pendiente llega: un mayday nuevo tras la reconexión aparece sin recargar.
  await demo.demo('mayday/LB-02');
  await expect(page.getByTestId('banner-mayday')).toHaveCount(2);
});

test('test_d48_a26_mayday_sin_incidente_en_perfil_y_enlace_previo', async ({ page, demo }) => {
  // Se cierra el mayday de J. Soto y el incidente (con sus cuadrillas desplegadas, D59).
  const soto = await demo.alarmaDe('J. Soto');
  expect((await demo.accion(`alarmas/${soto}/cerrar`, { confirmado_por: 'visual' })).ok).toBe(true);
  const inc = (await demo.entidades())['incidente'].id;
  const r = await demo.accion(`incidentes/${inc}/cerrar`);
  expect(r.status).toBe(409);
  const desplegadas = (await r.json()).detail.cuadrillas.map((c: { id: number }) => c.id);
  expect((await demo.accion(`incidentes/${inc}/cerrar`, { replegar: desplegadas })).ok).toBe(true);

  // Sin incidente abierto llega un mayday: se ve igual en la pantalla de perfil...
  await demo.demo('mayday/LB-02');
  await page.goto(demo.url);
  const banner = page.getByTestId('banner-mayday');
  await expect(banner).toHaveCount(1);
  await expect(banner.getByTestId('banner-titulo')).toHaveText('LB-02 · sin bombero enlazado');
  await expect(banner).toContainText('sin incidente abierto');
  await expect(page.getByTestId('estado-servidor')).toContainText('Sin incidente abierto');

  // ...y en el enlace previo, que es adonde lleva el perfil sin incidente (A4).
  await page.getByTestId('perfil-ci').click();
  await expect(page.getByTestId('pantalla-enlace')).toBeVisible();
  await expect(page.getByTestId('banner-mayday')).toHaveCount(1);
  await expect(page.getByTestId('banner-mayday')).toHaveAttribute('data-estado', 'activa');
});
