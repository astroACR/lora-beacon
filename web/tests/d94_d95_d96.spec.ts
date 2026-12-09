// Pruebas E2E para D94 (Carbón Neutro + clases corregidas), D95 (Hero + Cola 1+N-1) y D96 (Fases 1A–1B).

import { entrar, expect, test } from './servidor';

test('test_d94_paleta_carbon_neutro_y_clases_corregidas', async ({ page, demo }) => {
  await entrar(page, demo.url);
  await page.getByTestId('cambiar-tema').click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');

  const tokens = await page.evaluate(() => {
    const s = getComputedStyle(document.documentElement);
    return {
      lienzo: s.getPropertyValue('--color-fondo-lienzo').trim().toLowerCase(),
      superficie: s.getPropertyValue('--color-fondo-superficie').trim().toLowerCase(),
      superficieAlt: s.getPropertyValue('--color-fondo-superficie-alt').trim().toLowerCase(),
      mapaFondo: s.getPropertyValue('--mapa-fondo').trim().toLowerCase(),
      mapaCurva: s.getPropertyValue('--mapa-curva').trim().toLowerCase(),
    };
  });
  expect(tokens).toEqual({
    lienzo: '#0a0a0a',
    superficie: '#141414',
    superficieAlt: '#202020',
    mapaFondo: '#121212',
    mapaCurva: '#292929',
  });

  // Tab activo usa text-sobre-accion (#0A0A0A sobre #8AB4F8), no blanco omitido (espera transición CSS de 150 ms).
  await expect
    .poll(() => page.getByTestId('tab-por-compania').evaluate((el) => getComputedStyle(el).color))
    .toBe('rgb(10, 10, 10)');

  // Todos los encabezados de compañía tienen color de texto calculado (oscuro en claros, blanco en oscuros).
  const encabezados = await page.getByTestId('grupo-compania').evaluateAll((gs) =>
    gs.map((g) => {
      const hdr = g.firstElementChild as HTMLElement;
      const st = getComputedStyle(hdr);
      return { bg: st.backgroundColor, fg: st.color };
    }),
  );
  expect(encabezados.length).toBeGreaterThan(0);
  for (const h of encabezados) {
    expect(['rgb(10, 10, 10)', 'rgb(255, 255, 255)']).toContain(h.fg);
    expect(h.bg).not.toBe('rgb(75, 85, 99)'); // sin fallback #4B5563
  }
});

test('test_d95_hero_y_cola_compacta_con_5_maydays', async ({ page, demo }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await entrar(page, demo.url);

  // 1 mayday inicial: botón Centrar visible.
  await expect(page.getByTestId('centrar-mayday')).toBeVisible();

  // Escalamos a 4 maydays simultáneos: el mapa conserva ≥ 360 px aun con BarraSimulador visible.
  await demo.demo('mayday/LB-02');
  await demo.demo('mayday/LB-03');
  await demo.demo('mayday/LB-07');
  await expect(page.getByTestId('pila-mayday-compacta')).toBeVisible();
  const mapa4 = (await page.getByTestId('mapa').boundingBox())!;
  expect(mapa4.height).toBeGreaterThanOrEqual(360);

  // Sumamos 5º mayday (no identificado, que abre además la sección AvisosColumna): el mapa sigue visible ≥ 260 px.
  await demo.demo('no-identificado/mayday');

  await expect(page.getByTestId('resumen-pila-mayday')).toContainText('5 MAYDAYS · 5 SIN RECONOCER');
  await expect(page.getByTestId('motivo-cierre-bloqueado')).toContainText('5 maydays sin cerrar');
  await expect(page.getByTestId('banner-mayday')).toHaveCount(5);

  const mapaBox = (await page.getByTestId('mapa').boundingBox())!;
  expect(mapaBox.height).toBeGreaterThanOrEqual(260);

  // Reconocer 1-tap desde la cola compacta.
  const primerCola = page.getByTestId('cola-mayday').getByTestId('banner-mayday').first();
  await primerCola.getByTestId('reconocer').click();
  await expect(page.getByTestId('resumen-pila-mayday')).toContainText('5 MAYDAYS · 4 SIN RECONOCER');

  // Promover ítem de la cola al Hero con 1 tap.
  const segundoCola = page.getByTestId('cola-mayday').getByTestId('banner-mayday').nth(1);
  const tituloPromovido = (await segundoCola.getByTestId('banner-titulo').textContent())!;
  await segundoCola.getByRole('button').first().click();
  await expect(page.getByTestId('banner-mayday').first().getByTestId('banner-titulo')).toHaveText(tituloPromovido);

  // D48: en Personal y RF con 5 maydays, <main> no colapsa.
  await page.getByTestId('nav-cuadrillas').click();
  const mainPersonal = (await page.locator('main').boundingBox())!;
  expect(mainPersonal.height).toBeGreaterThanOrEqual(250);

  await page.getByTestId('nav-rf').click();
  const mainRf = (await page.locator('main').boundingBox())!;
  expect(mainRf.height).toBeGreaterThanOrEqual(250);
});

test('test_d96_fase1a_1b_densidad_divisor_presets_y_retrato', async ({ page, demo }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await entrar(page, demo.url);

  // 1A: reloj en barra superior, # baliza y badges de especialidad en filas.
  await expect(page.getByTestId('reloj-actual')).toBeVisible();
  await expect(page.getByTestId('reloj-actual')).toContainText(/\d{2}:\d{2}/);
  expect(await page.getByTestId('baliza-id').count()).toBeGreaterThan(0);

  // 1B horizontal: divisor táctil y persistencia en localStorage.
  const panel = page.getByTestId('panel-personal-operativo');
  const anchoInicial = (await panel.boundingBox())!.width;
  expect(Math.round(anchoInicial)).toBe(480);

  const divBox = (await page.getByTestId('divisor-paneles').boundingBox())!;
  const cx = divBox.x + divBox.width / 2;
  const cy = divBox.y + divBox.height / 2;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  await page.mouse.move(cx - 80, cy, { steps: 6 });
  await page.mouse.up();

  const anchoArrastrado = (await panel.boundingBox())!.width;
  expect(anchoArrastrado).toBeGreaterThan(anchoInicial + 40);

  // Persiste tras recargar la página.
  await page.reload();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  const anchoRecargado = (await page.getByTestId('panel-personal-operativo').boundingBox())!.width;
  expect(Math.round(anchoRecargado)).toBe(Math.round(anchoArrastrado));

  // Presets rápidos: Mapa+ y Estándar.
  await page.getByTestId('preset-mapa').click();
  expect(Math.round((await panel.boundingBox())!.width)).toBe(360);
  await page.getByTestId('preset-default').click();
  expect(Math.round((await panel.boundingBox())!.width)).toBe(480);

  // 1B retrato (tablet vertical 800×1280): h-screen sin scroll global, mapa >= 300 px y tarjetas en grilla.
  await page.setViewportSize({ width: 800, height: 1280 });
  await expect(page.getByTestId('pantalla-operativa')).toHaveAttribute('data-orientacion', 'vertical');
  await expect(page.getByTestId('divisor-paneles')).toHaveAttribute('data-orientacion', 'vertical');
  const scrollDoc = await page.evaluate(() => document.documentElement.scrollHeight);
  expect(scrollDoc).toBeLessThanOrEqual(1280);

  const mapaRetrato = (await page.getByTestId('mapa').boundingBox())!;
  expect(mapaRetrato.height).toBeGreaterThanOrEqual(300);
  expect(await page.getByTestId('tarjeta-grupo-vertical').count()).toBeGreaterThan(0);
});
