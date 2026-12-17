// D89: Operación en 1 y 2 pantallas y Paneles 1 / 2 / 3 (selector en barra de 56 px sin romper
// SIS-UI-01, Panel 2 con barra lateral colapsable, tarjeta roja en mayday, drag & drop + táctil
// ≥ 48 px, confirmación en cuadrilla desplegada/líder, auto-expansión en Pantalla 1, anulación
// manual, vista dividida >= 1440 px en Pantalla 2 y fallback al modo default al desconectar).

import type { Page } from '@playwright/test';
import { entrar, expect, test } from './servidor';

async function sinDesplazamiento(page: Page, ancho: number, alto: number): Promise<void> {
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  const lista = await page.getByTestId('lista-personal').evaluate((e) => ({ alto: e.scrollHeight, visible: e.clientHeight }));
  expect(lista.alto).toBeLessThanOrEqual(lista.visible);
  const barra = await page.getByTestId('barra-superior').evaluate((e) => ({ ancho: e.scrollWidth, visible: e.clientWidth }));
  expect(barra.ancho).toBeLessThanOrEqual(barra.visible);
  const doc = await page.evaluate(() => ({ alto: document.documentElement.scrollHeight, ancho: document.documentElement.scrollWidth }));
  expect(doc.alto).toBeLessThanOrEqual(alto);
  expect(doc.ancho).toBeLessThanOrEqual(ancho);
}

test('test_d89_flujo_1_pantalla_sin_scroll_y_navegacion_paneles', async ({ page, demo }) => {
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

  await entrar(page, demo.url, 'ci');
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('selector-paneles')).toBeVisible();
  await sinDesplazamiento(page, 1280, 800);

  await page.setViewportSize({ width: 1180, height: 820 });
  await sinDesplazamiento(page, 1180, 820);

  // Recargar con sesión activa conserva barra y sin scroll (incluye chip "Activar sonido").
  await page.reload();
  await expect(page.getByTestId('activar-sonido')).toBeVisible();
  await sinDesplazamiento(page, 1180, 820);

  await page.setViewportSize({ width: 1280, height: 800 });

  // Navegar Mapa -> Personal -> RF -> Mapa desde TopBar.
  await page.getByTestId('nav-cuadrillas').click();
  await expect(page.getByTestId('pantalla-cuadrillas')).toBeVisible();
  await expect(page.getByTestId('panel-personal')).toBeVisible();

  await page.getByTestId('nav-rf').click();
  await expect(page.getByTestId('pantalla-rf')).toBeVisible();
  await expect(page.getByTestId('panel-rf')).toBeVisible();

  await page.getByTestId('nav-mapa').click();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();

  expect(externas).toEqual([]);
  expect(errores).toEqual([]);
});

test('test_d89_panel2_tarjetas_mayday_colapso_lateral_dnd_tactil_y_confirmacion', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ci');
  await page.getByTestId('nav-cuadrillas').click();
  await expect(page.getByTestId('panel-personal')).toBeVisible();

  // La cuadrilla C2 (J. Soto en mayday) aparece resaltada con insignia MAYDAY.
  const c2Card = page.getByTestId('tarjeta-cuadrilla-personal').filter({ hasText: 'C2' });
  await expect(c2Card).toContainText('MAYDAY');

  // El banner sigue visible en la vista principal del mapa/pantalla.
  await expect(page.getByTestId('banner-mayday')).toBeVisible();

  // Columna izquierda muestra personal agrupado por compañía / Comandancia (20 bomberos enlazados).
  const colPersonal = page.getByTestId('columna-personal-companias');
  await expect(colPersonal).toBeVisible();
  await expect(colPersonal.getByTestId('tarjeta-personal')).toHaveCount(20);

  // Capturas 1280x800 en claro y oscuro de Panel 2.
  await page.screenshot({ path: 'test-results/capturas/multipantalla/panel2-claro.png' });
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.screenshot({ path: 'test-results/capturas/multipantalla/panel2-oscuro.png' });
  await page.getByTestId('cambiar-tema').click();

  // Localizar cuadrilla C4 (replegada) y C3 (desplegada) desde entidades del servidor.
  const entidades = await demo.entidades();
  const c4 = Object.values(entidades).find((e) => e.tipo === 'cuadrilla' && e.nombre === 'C4')!;
  const c4Card = page.locator(`[data-testid="tarjeta-cuadrilla-personal"][data-cuadrilla-id="${c4.id}"]`);

  // 1) Asignar el primero sin asignar (A. Pérez) por arrastrar y soltar (drag & drop).
  const perezId = await demo.bomberoId('A. Pérez');
  await colPersonal.locator(`[data-testid="tarjeta-personal"][data-bombero-id="${perezId}"]`).dragTo(c4Card);
  await expect(c4Card.getByTestId('miembro-cuadrilla-item')).toHaveCount(4);

  // 2) Asignar I. Navarro por el modal táctil (>= 48 px).
  const navarroId = await demo.bomberoId('I. Navarro');
  await colPersonal.locator(`[data-testid="btn-asignar-bombero"][data-bombero="${navarroId}"]`).click();
  const modalMover = page.getByTestId('modal-mover-bombero');
  await expect(modalMover).toBeVisible();
  const caja = await modalMover.getByTestId(`mover-a-cuadrilla-${c4.id}`).boundingBox();
  expect(caja!.height).toBeGreaterThanOrEqual(48);
  await modalMover.getByTestId(`mover-a-cuadrilla-${c4.id}`).click();
  await expect(c4Card.getByTestId('miembro-cuadrilla-item')).toHaveCount(5);

  // Mover a un integrante/líder de una cuadrilla desplegada (S. Reyes, líder de C3) exige confirmación.
  const reyesId = await demo.bomberoId('S. Reyes');
  await page.locator(`[data-testid="btn-mover-bombero"][data-bombero="${reyesId}"]`).click();
  await expect(page.getByTestId('modal-mover-bombero')).toBeVisible();
  await page.getByTestId('mover-a-pm').click();

  const modalConfirmar = page.getByTestId('modal-confirmar-movimiento');
  await expect(modalConfirmar).toBeVisible();
  await expect(modalConfirmar).toContainText('S. Reyes');

  await modalConfirmar.getByTestId('confirmar-movimiento').click();
  await expect(colPersonal.locator(`[data-testid="btn-asignar-bombero"][data-bombero="${reyesId}"]`)).toHaveText('Asignar');

  const bitacora = await demo.bitacora();
  expect(bitacora.some((e) => e.tipo === 'miembro_retirado' && e.detalle?.bombero_id === reyesId)).toBe(true);
});

test('test_d89_dos_pantallas_expansion_manual_fallback_y_vista_dividida', async ({ page, context, demo }) => {
  await entrar(page, demo.url, 'ci');
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('lista-personal')).toBeVisible();

  // Abrir Pantalla 2 en otra pestaña/ventana (?pantalla=secundaria).
  const page2 = await context.newPage();
  await page2.setViewportSize({ width: 1280, height: 800 });
  await page2.goto(`${demo.url}/?pantalla=secundaria`);
  await expect(page2.getByTestId('rol-pantalla-secundaria')).toHaveAttribute('aria-pressed', 'true');
  await page2.getByTestId('perfil-ayudante_general').click();

  await expect(page2.getByTestId('pantalla-secundaria')).toBeVisible();
  await expect(page2.getByTestId('panel-personal')).toBeVisible();

  // Pantalla 1 expande automáticamente el mapa ocultando la lista lateral, manteniendo PilaMayday.
  await expect(page.getByTestId('badge-p2-activa')).toBeVisible();
  await expect(page.getByTestId('lista-personal')).toHaveCount(0);
  await expect(page.getByTestId('chip-mapa-expandido')).toBeVisible();
  await expect(page.getByTestId('banner-mayday')).toBeVisible();
  await page.screenshot({ path: 'test-results/capturas/multipantalla/p1-expandido-claro.png' });

  // Anulación manual en Pantalla 1: mostrar y volver a ocultar la lista lateral.
  await page.getByTestId('toggle-lista-manual').click();
  await expect(page.getByTestId('lista-personal')).toBeVisible();
  await page.getByTestId('toggle-lista-manual').click();
  await expect(page.getByTestId('lista-personal')).toHaveCount(0);

  // En Pantalla 2 a 1280 px no se ofrece vista dividida; al pasar a RF se ve PilaMayday + PanelRF.
  await expect(page2.getByTestId('toggle-vista-dividida')).toHaveCount(0);
  await page2.getByTestId('tab-sec-rf').click();
  await expect(page2.getByTestId('panel-rf')).toBeVisible();
  await expect(page2.getByTestId('pila-mayday-secundaria')).toBeVisible();

  // A 1480 px se habilita la vista dividida (Paneles 2 y 3 simultáneos).
  await page2.setViewportSize({ width: 1480, height: 900 });
  await expect(page2.getByTestId('toggle-vista-dividida')).toBeVisible();
  await page2.getByTestId('toggle-vista-dividida').click();
  await expect(page2.getByTestId('sec-vista-dividida')).toBeVisible();
  await expect(page2.getByTestId('panel-personal')).toBeVisible();
  await expect(page2.getByTestId('panel-rf')).toBeVisible();
  await page2.screenshot({ path: 'test-results/capturas/multipantalla/p2-dividida-1480.png' });

  // Al desconectar Pantalla 2, Pantalla 1 cae sola al modo default de 1 pantalla.
  await page2.close();
  await expect(page.getByTestId('lista-personal')).toBeVisible();
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  await expect(page.getByTestId('selector-paneles')).toBeVisible();
  await expect(page.getByTestId('nav-cuadrillas')).toBeVisible();
  await expect(page.getByTestId('nav-rf')).toBeVisible();
});
