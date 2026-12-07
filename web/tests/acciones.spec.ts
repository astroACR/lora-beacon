// P5: acciones de la interfaz contra el servidor real en modo demo (DATOS SIMULADOS), con el
// escenario de la maqueta. Cada prueba tiene su propio servidor (tests/servidor.ts) y termina
// revisando la bitácora: cada acción queda con hora y perfil (SIS-CON-09, SW-ASG-04).

import type { Page } from '@playwright/test';
import { entrar, expect, test } from './servidor';

const HORA_ISO = /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$/;

function encabezado(page: Page, texto: string) {
  return page.getByTestId('encabezado-cuadrilla').filter({ hasText: texto });
}

function fila(page: Page, nombre: string) {
  return page.getByTestId('fila-bombero').filter({ hasText: nombre });
}

async function sinDesplazamientoPagina(page: Page): Promise<void> {
  const pagina = await page.evaluate(() => ({
    alto: document.documentElement.scrollHeight,
    visible: document.documentElement.clientHeight,
  }));
  expect(pagina.alto).toBeLessThanOrEqual(pagina.visible);
}

test('test_sis_con_09_sis_con_11_d31_reconocer_y_cerrar_mayday_con_confirmado_por', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ayudante_general');
  const banner = page.getByTestId('banner-mayday');
  await expect(banner).toHaveAttribute('data-estado', 'activa');

  // Reconocer registra hora y perfil y NO cierra (SIS-CON-09, SIS-CON-11).
  await banner.getByTestId('reconocer').click();
  await expect(banner).toHaveAttribute('data-estado', 'reconocida');
  await expect(banner).toContainText(/Reconocido \d\d:\d\d · perfil Ayudante general · falta confirmar/);
  await expect(banner.getByTestId('reconocer')).toHaveCount(0);
  await expect(page.getByTestId('contador-mayday')).toHaveText('1 mayday');

  // SW-UI-08: al recargar vuelve directo a la operativa, con el estado del servidor.
  await page.reload();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('banner-mayday')).toHaveAttribute('data-estado', 'reconocida');

  // "Emergencia superada" solo con "Confirmado por"; "Otro" exige texto (D31).
  await page.getByTestId('cerrar-mayday').click();
  const modal = page.getByTestId('modal-cerrar-mayday');
  await expect(modal).toContainText('J. Soto');
  await expect(modal).toContainText('Reconocido');
  const cerrar = modal.getByTestId('emergencia-superada');
  await expect(cerrar).toBeDisabled();
  await modal.getByTestId('confirmado-otro').check();
  await expect(cerrar).toBeDisabled();
  await modal.getByTestId('confirmado-texto').fill('Contacto con el líder de C2 en el PM');
  await expect(cerrar).toBeEnabled();
  await cerrar.click();
  await expect(modal).toHaveCount(0);
  await expect(page.getByTestId('banner-mayday')).toHaveCount(0);
  await expect(page.getByTestId('contador-mayday')).toHaveCount(0);
  await expect(fila(page, 'J. Soto')).not.toHaveAttribute('data-estado', 'mayday');

  const b = await demo.bitacora();
  const ack = b.find((e) => e.tipo === 'alarma_reconocida')!;
  const cierre = b.find((e) => e.tipo === 'alarma_cerrada')!;
  expect(ack.perfil).toBe('ayudante_general');
  expect(cierre.perfil).toBe('ayudante_general');
  expect(cierre.detalle).toMatchObject({ confirmado_por: 'otro', confirmado_texto: 'Contacto con el líder de C2 en el PM' });
  for (const e of [ack, cierre]) expect(e.ts).toMatch(HORA_ISO);
});

test('test_sis_con_10_d31_cancelado_por_bombero_visible_hasta_cerrarlo', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await demo.demo('cancelar/LB-06');
  const banner = page.getByTestId('banner-mayday');
  await expect(banner).toHaveAttribute('data-estado', 'cancelada');
  await expect(banner).toContainText('CANCELADO');
  // Desde cancelado solo se ofrece cerrar, con el mismo flujo (A7, SIS-CON-11).
  await expect(banner.getByTestId('reconocer')).toHaveCount(0);
  await banner.getByTestId('cerrar-mayday').click();
  const modal = page.getByTestId('modal-cerrar-mayday');
  await expect(modal).toContainText('Cancelado por bombero');
  await modal.getByTestId('confirmado-radiofrecuencia').check();
  await modal.getByTestId('emergencia-superada').click();
  await expect(page.getByTestId('banner-mayday')).toHaveCount(0);
  const cierre = (await demo.bitacora()).find((e) => e.tipo === 'alarma_cerrada')!;
  expect(cierre.detalle).toMatchObject({ confirmado_por: 'radiofrecuencia' });
  expect(cierre.perfil).toBe('ci');
});

test('test_sw_asg_01_a10_d78_d80_armar_cuadrilla_desde_el_mapa_desplegar_reordenar_y_replegar', async ({ page, demo }) => {
  await entrar(page, demo.url, 'operador_rf');
  // SW-UI-03: Operador de RF abre en Vista Técnica RF; vuelve a la operativa para armar la cuadrilla.
  await expect(page.getByTestId('pantalla-rf')).toBeVisible();
  await page.getByTestId('nav-mapa').click();
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  const navarro = await demo.bomberoId('I. Navarro');
  const bravo = await demo.bomberoId('O. Bravo');

  // A10: la selección parte desde el mapa (tarjeta de inspección → "Asignar / Cambiar cuadrilla").
  await page.locator(`[data-marcador="bombero:${navarro}"]`).click();
  await page.getByTestId('tarjeta-inspeccion').getByTestId('asignar-cuadrilla').click();
  const modal = page.getByTestId('modal-cuadrilla');
  await expect(modal).toBeVisible();

  // D78: filas de al menos 48 px, usables con guantes.
  const altos = await modal.getByTestId('fila-integrante').evaluateAll((es) => es.map((e) => e.getBoundingClientRect().height));
  expect(altos).toHaveLength(20);
  for (const h of altos) expect(h).toBeGreaterThanOrEqual(48);
  await expect(modal.locator(`[data-bombero="${navarro}"] input`)).toBeChecked();
  await modal.locator(`[data-bombero="${bravo}"] input`).check();
  await modal.getByTestId(`lider-${bravo}`).click();
  // D80: 2 integrantes < N_mín_cuadrilla = 5: aviso, sin bloquear.
  await expect(modal.getByTestId('aviso-minimo')).toContainText('2 integrantes; el mínimo es 5');
  await modal.getByTestId('nombre-cuadrilla').fill('C5');
  await modal.getByTestId('tarea-cuadrilla').fill('Apoyo flanco este');
  await modal.getByTestId('guardar-cuadrilla').click();
  await expect(modal).toHaveCount(0);

  // D57: la cuadrilla nueva queda al final de la lista, replegada; el líder primero (★).
  const titulos = page.getByTestId('encabezado-cuadrilla');
  await expect(titulos.last()).toContainText('C5 · Apoyo flanco este');
  await expect(titulos.last()).toContainText('Replegada');
  await expect(page.getByTestId('grupo-cuadrilla').last().getByTestId('fila-bombero').first()).toContainText('★');
  await expect(page.getByTestId('grupo-cuadrilla').last().getByTestId('fila-bombero').first()).toContainText('O. Bravo');
  await sinDesplazamientoPagina(page);

  // Tarjeta de la cuadrilla (encabezado de 32 px → acciones de 44 px): Desplegar con aviso (D80).
  await encabezado(page, 'C5').click();
  const tarjeta = page.getByTestId('tarjeta-cuadrilla');
  await expect(tarjeta.getByTestId('aviso-minimo')).toBeVisible();
  for (const b of await tarjeta.getByRole('button').all()) expect((await b.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await tarjeta.getByTestId('desplegar-replegar').click();
  await expect(tarjeta.getByTestId('estado-cuadrilla')).toContainText('Desplegada desde las');
  await expect(page.getByTestId('toast').filter({ hasText: 'desplegada con 2 integrantes (mínimo 5)' })).toBeVisible();
  await expect(fila(page, 'I. Navarro')).not.toContainText('—'); // su tiempo desplegado corre (D56)

  // D57: el CI la sube un lugar en la lista.
  await tarjeta.getByTestId('subir-cuadrilla').click();
  await expect(titulos.nth(3)).toContainText('C5');
  await expect(titulos.nth(4)).toContainText('C4');

  await tarjeta.getByTestId('desplegar-replegar').click();
  await expect(tarjeta.getByTestId('estado-cuadrilla')).toContainText('Replegada');

  const b = await demo.bitacora();
  const tipos = b.map((e) => e.tipo);
  for (const t of ['cuadrilla_creada', 'miembro_agregado', 'lider_cambiado', 'tarea_cambiada', 'cuadrilla_desplegada', 'cuadrillas_ordenadas', 'cuadrilla_replegada'])
    expect(tipos, t).toContain(t);
  const nuevas = b.slice(b.findLastIndex((e) => e.tipo === 'cuadrilla_creada')); // las anteriores son del simulador
  for (const e of nuevas) expect(e.perfil, e.tipo).toBe('operador_rf');
  const despliegue = nuevas.find((e) => e.tipo === 'cuadrilla_desplegada')!;
  expect(despliegue.detalle).toMatchObject({ integrantes: 2, bajo_minimo: { integrantes: 2, minimo: 5 } });
});

test('test_sw_asg_03_sw_asg_04_editar_cuadrilla_integrantes_lider_y_tarea', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const navarro = await demo.bomberoId('I. Navarro');
  await encabezado(page, 'C1').click();
  await page.getByTestId('tarjeta-cuadrilla').getByTestId('editar-cuadrilla').click();
  const modal = page.getByTestId('modal-cuadrilla');
  await expect(modal.getByTestId('destino-cuadrilla')).toHaveValue(/\d+/);
  await expect(modal.locator('[data-testid="fila-integrante"] input:checked')).toHaveCount(5);
  await modal.locator(`[data-bombero="${navarro}"] input`).check();
  await modal.getByTestId(`lider-${navarro}`).click();
  await modal.getByTestId('tarea-cuadrilla').fill('Línea norte, sector alto');
  await expect(modal.getByTestId('aviso-minimo')).toHaveCount(0); // 6 ≥ 5
  await modal.getByTestId('guardar-cuadrilla').click();
  await expect(encabezado(page, 'C1')).toContainText('C1 · Línea norte, sector alto');
  const c1 = page.getByTestId('grupo-cuadrilla').filter({ has: encabezado(page, 'C1') });
  await expect(c1.getByTestId('fila-bombero')).toHaveCount(6);
  await expect(c1.getByTestId('fila-bombero').first()).toContainText('★');
  await expect(c1.getByTestId('fila-bombero').first()).toContainText('I. Navarro');
  // SW-ASG-03: entra a una cuadrilla desplegada y cuenta desde que entra (D56).
  await expect(fila(page, 'I. Navarro')).toContainText('0 h 00');
  const tipos = (await demo.bitacora()).slice(-3).map((e) => e.tipo);
  expect(tipos).toEqual(['miembro_agregado', 'lider_cambiado', 'tarea_cambiada']);
});

test('test_d59_disolver_cuadrilla_desplegada_con_aviso', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await encabezado(page, 'C4').click();
  await page.getByTestId('tarjeta-cuadrilla').getByTestId('disolver-cuadrilla').click();
  const modal = page.getByTestId('modal-disolver');
  await modal.getByTestId('disolver-confirmar').click();
  // Está desplegada: primero el aviso de D59 (hora, integrantes, tarea y zona aproximada).
  const aviso = modal.getByTestId('aviso-d59');
  await expect(aviso).toContainText('Vigía y patrullaje oeste');
  await expect(aviso).toContainText('B. Araya');
  await expect(aviso).toContainText(/19H \d{6} E \d{7} N/);
  await expect(encabezado(page, 'C4')).toHaveCount(1); // nada cambió sin confirmar
  await modal.getByTestId('disolver-confirmar-d59').click();
  await expect(encabezado(page, 'C4')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20); // siguen en la lista, en el PM
  await expect(encabezado(page, 'Sin asignar · en PM')).toHaveCount(1);
  const tipos = (await demo.bitacora()).slice(-2).map((e) => e.tipo);
  expect(tipos).toEqual(['cuadrilla_replegada', 'cuadrilla_disuelta']);
});

test('test_sw_asg_05_a11_d78_nodo_sin_enlazar_se_enlaza_y_despliega_en_cuadrilla_nueva', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await demo.demo('nodo-tardio');
  // D87: el aviso va en Alarmas, encima del registro.
  const aviso = page.getByTestId('panel-alarmas').getByTestId('sin-enlazar');
  await expect(aviso).toContainText('Nodo sin enlazar detectado: LB-21');
  await expect(page.getByTestId('lista-personal').getByTestId('sin-enlazar')).toHaveCount(0);
  await sinDesplazamientoPagina(page);

  await aviso.getByTestId('enlazar-ahora').click();
  const modal = page.getByTestId('modal-nodo-tardio');
  await expect(modal.getByTestId('tardio-desplegar')).toBeDisabled();
  await modal.getByTestId('tardio-nombre').fill('C. Mendoza');
  await expect(modal.getByTestId('tardio-desplegar')).toBeDisabled(); // nadie sale solo
  // A11: cualquier bombero puede ser compañero, también uno de una cuadrilla desplegada.
  const flores = await demo.bomberoId('K. Flores');
  const navarro = await demo.bomberoId('I. Navarro');
  await modal.locator(`[data-testid="fila-companero"][data-bombero="${flores}"] input`).check();
  await modal.locator(`[data-testid="fila-companero"][data-bombero="${navarro}"] input`).check();
  await expect(modal.getByTestId('aviso-minimo')).toContainText('3 integrantes; el mínimo es 5');
  // El bombero recién enlazado puede ser el líder (pedido del autor al revisar P5).
  await expect(modal.getByTestId('fila-nuevo')).toContainText('C. Mendoza');
  await modal.getByTestId('lider-nuevo').click();
  await expect(modal.getByTestId('lider-nuevo')).toHaveAttribute('aria-pressed', 'true');
  await modal.getByTestId('tardio-tarea').fill('Apoyo segundo carro');
  await modal.getByTestId('tardio-desplegar').click();
  await expect(modal).toHaveCount(0);

  await expect(page.getByTestId('sin-enlazar')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(21);
  const c5 = encabezado(page, 'C5 · Apoyo segundo carro');
  await expect(c5).toBeVisible();
  await expect(c5).not.toContainText('Replegada');
  const grupo = page.getByTestId('grupo-cuadrilla').filter({ has: c5 });
  await expect(grupo.getByTestId('fila-bombero')).toHaveCount(3);
  await expect(grupo.getByTestId('fila-bombero').first()).toContainText('★');
  await expect(grupo.getByTestId('fila-bombero').first()).toContainText('C. Mendoza'); // líder: el recién enlazado

  const b = await demo.bitacora();
  const desde = b.findIndex((e) => e.tipo === 'asignacion_abierta' && JSON.stringify(e.detalle).includes('LB-21'));
  expect(desde).toBeGreaterThanOrEqual(0);
  const tipos = b.slice(desde).map((e) => e.tipo);
  expect(tipos[0]).toBe('asignacion_abierta');
  expect(tipos).toContain('cuadrilla_creada');
  const despliegue = b.slice(desde).find((e) => e.tipo === 'cuadrilla_desplegada')!;
  expect(despliegue.detalle).toMatchObject({ bajo_minimo: { integrantes: 3, minimo: 5 } });
});

test('test_d63_d68_cambiar_equipo_y_quitar_en_la_operativa', async ({ page, demo }) => {
  await entrar(page, demo.url);

  // Cambiar equipo: la misma persona, en la misma fila, con otro wearable (D63).
  await fila(page, 'I. Navarro').click();
  await page.getByTestId('tarjeta-inspeccion').getByTestId('cambiar-equipo').click();
  const cambio = page.getByTestId('modal-cambiar-equipo');
  await cambio.getByTestId('cambio-codigo').fill('lb-99');
  await cambio.getByTestId('cambio-confirmar').click();
  await expect(cambio.getByTestId('cambio-error')).toContainText('LB-99 no está registrado');
  await cambio.getByTestId('cambio-codigo').fill('lb-21');
  await cambio.getByTestId('cambio-confirmar').click();
  await expect(cambio).toHaveCount(0);
  await expect(page.getByTestId('tarjeta-inspeccion')).toContainText('I. Navarro (LB-21)');
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);

  // Con un mayday sin cerrar no se quita (D63).
  await fila(page, 'J. Soto').click();
  await page.getByTestId('tarjeta-inspeccion').getByTestId('quitar').click();
  let quitar = page.getByTestId('modal-quitar');
  await quitar.getByTestId('motivo-sale_del_incidente').check();
  await quitar.getByTestId('quitar-confirmar').click();
  await expect(quitar.getByTestId('quitar-bloqueado')).toContainText('mayday sin cerrar');
  await quitar.getByRole('button', { name: 'Cancelar' }).click();
  await expect(fila(page, 'J. Soto')).toHaveCount(1);

  // En una cuadrilla desplegada: aviso y confirmación antes de sacarlo de la lista (D63).
  await fila(page, 'P. Rojas').click();
  await page.getByTestId('tarjeta-inspeccion').getByTestId('quitar').click();
  quitar = page.getByTestId('modal-quitar');
  await expect(quitar.getByTestId('quitar-confirmar')).toBeDisabled(); // motivo obligatorio
  await quitar.getByTestId('motivo-sale_del_incidente').check();
  await quitar.getByTestId('quitar-confirmar').click();
  await expect(quitar.getByTestId('aviso-quitar')).toContainText('Está en la cuadrilla C1, desplegada desde las');
  await expect(fila(page, 'P. Rojas')).toHaveCount(1); // nada cambió sin confirmar
  await quitar.getByTestId('confirmar-quitar').click();
  await expect(fila(page, 'P. Rojas')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(19);

  const b = await demo.bitacora();
  const cambioB = b.find((e) => e.tipo === 'equipo_cambiado')!;
  expect(cambioB.detalle).toMatchObject({ nombre: 'I. Navarro', antes: 'LB-19', despues: 'LB-21' });
  const cerrada = b.filter((e) => e.tipo === 'asignacion_cerrada').at(-1)!;
  expect(JSON.stringify(cerrada.detalle)).toContain('sale_del_incidente');
  for (const e of [cambioB, cerrada]) expect(e.perfil).toBe('ci');
});

test('test_sw_asg_06_d77_identificar_nodo_pista_y_marca_ajeno', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await demo.demo('no-identificado');
  await expect(page.getByTestId('columna-mapa').getByTestId('notif-no-identificados')).toBeVisible();
  await page.getByTestId('btn-notif-resolver-personal').click();

  const seccion = page.getByTestId('panel-personal').getByTestId('no-identificados');
  const filaNodo = seccion.getByTestId('fila-no-identificado');
  await expect(filaNodo).toContainText('!0badcafe');
  // Pista automática: N. Silva (LB-12) está SIN REPORTE y se calló poco antes (D77). Los equipos
  // que siguen latiendo no aparecen. Sugiere; no decide.
  await expect(filaNodo.getByTestId('pista-aviso')).toContainText('LB-12 (N. Silva) dejó de reportar');

  // Marcar ajeno: pasa a la sección plegada, pero su mayday se sigue mostrando.
  await filaNodo.getByTestId('marcar-ajeno').click();
  await expect(page.getByTestId('no-identificados')).toHaveCount(0);
  const ajenos = page.getByTestId('ajenos');
  await expect(ajenos).toContainText('Ajenos (1)');
  await expect(ajenos.getByTestId('fila-no-identificado')).toHaveCount(0); // plegada
  await demo.demo('no-identificado/mayday');
  await expect(page.locator('[data-testid="banner-mayday"]', { hasText: 'Equipo no identificado · !0badcafe' })).toBeVisible();
  await expect(page.getByTestId('panel-alarmas').getByTestId('banner-mayday')).toHaveCount(2);
  await expect(page.getByTestId('contador-mayday')).toHaveText('2 mayday');

  // Se deshace al desplegar la sección Ajenos en Panel Personal.
  await ajenos.getByTestId('ver-ajenos').click();
  await expect(ajenos.getByTestId('fila-no-identificado')).toContainText('!0badcafe');
  await ajenos.getByTestId('marcar-ajeno').click();
  await expect(page.getByTestId('ajenos')).toHaveCount(0);
  await expect(page.getByTestId('no-identificados')).toBeVisible();

  // Identificar como un equipo nuevo: queda registrado y aparece como wearable disponible.
  await page.getByTestId('no-identificados').getByTestId('identificar-nodo').click();
  const modal = page.getByTestId('modal-identificar');
  await expect(modal.getByTestId('pista')).toContainText('LB-12');
  await modal.getByTestId('caso-nuevo').check();
  await modal.getByTestId('id-etiqueta').fill('lb-90');
  await modal.getByTestId('id-tipo').selectOption('wearable');
  await modal.getByTestId('identificar-confirmar').click();
  await expect(modal).toHaveCount(0);
  await expect(page.getByTestId('no-identificados')).toHaveCount(0);
  await expect(page.locator('[data-testid="banner-mayday"]', { hasText: 'LB-90' })).toBeVisible();

  const b = await demo.bitacora();
  const marcas = b.filter((e) => e.tipo === 'nodo_ajeno');
  expect(marcas.map((e) => e.detalle!.ajeno)).toEqual([true, false]);
  const id = b.find((e) => e.tipo === 'nodo_identificado')!;
  expect(id.detalle).toMatchObject({ dispositivo_id: 'LB-90', equipo_nuevo: true });
  for (const e of [...marcas, id]) expect(e.perfil).toBe('ci');
});

test('test_t_zona_y_t_rastro_se_cambian_durante_el_incidente', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await expect(page.locator('[data-testid="encabezado-cuadrilla"][data-rotar="true"]')).toHaveCount(1); // C3: 3 h 05 > 3 h
  await page.getByTestId('sel-tzona').selectOption('240');
  // El servidor recalcula la alerta de T_zona (D56): 3 h 05 < 4 h.
  await expect(page.locator('[data-testid="encabezado-cuadrilla"][data-rotar="true"]')).toHaveCount(0);
  await expect(page.locator('[data-alerta-t-zona="true"]')).toHaveCount(0);
  await page.getByTestId('rastro-1h').click();
  await expect(page.getByTestId('rastro-1h')).toHaveAttribute('aria-pressed', 'true');
  const cambios = (await demo.bitacora()).filter((e) => e.tipo === 'incidente_parametros');
  expect(cambios).toHaveLength(2);
  expect(JSON.stringify(cambios)).toContain('240');
  expect(JSON.stringify(cambios)).toContain('1h');
});

test('test_a18_barra_del_simulador_con_demo', async ({ page, demo }) => {
  await entrar(page, demo.url);
  // El simulador parte colapsado por defecto y se despliega con el texto destacado bajo el mapa.
  await expect(page.getByTestId('barra-simulador')).toHaveCount(0);
  await page.getByTestId('toggle-simulador').click();
  const barra = page.getByTestId('barra-simulador');
  await expect(barra).toContainText(/datos simulados/i);
  // El simulador inyecta en la misma cola que la ingesta real: el motor decide el estado.
  await barra.getByTestId('sim-equipo').selectOption('LB-11');
  await barra.getByTestId('sim-mayday').click();
  await expect(page.getByTestId('banner-mayday')).toHaveCount(2);
  await expect(fila(page, 'V. Morales')).toHaveAttribute('data-estado', 'mayday');
  // SIS-INT-03: aviso fijo (sin desvanecerse) en la barra, aviso en la columna del mapa y toast.
  await barra.getByTestId('sim-gateway').click();
  const chip = page.getByTestId('enlace-gateway');
  await expect(chip).toContainText('Sin enlace con el gateway');
  await expect(chip).not.toHaveClass(/animate-pulse/);
  await expect(page.getByTestId('panel-alarmas').getByTestId('aviso-sin-gateway')).toContainText(/Sin enlace con el gateway desde las \d\d:\d\d/);
  await expect(page.getByTestId('toast').filter({ hasText: 'Pérdida de conexión USB con el gateway' })).toBeVisible();
  await sinDesplazamientoPagina(page);
  await barra.getByTestId('sim-gateway').click();
  await expect(chip).not.toContainText('Sin enlace');
  await expect(page.getByTestId('aviso-sin-gateway')).toHaveCount(0);
  await expect(page.getByTestId('toast').filter({ hasText: 'Enlace USB con el gateway restablecido' })).toBeVisible();
  // Simular no es una acción de un operador: no va a la bitácora.
  expect((await demo.bitacora()).filter((e) => e.tipo.startsWith('alarma'))).toEqual([]);
});
