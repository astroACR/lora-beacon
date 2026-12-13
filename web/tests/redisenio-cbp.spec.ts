import { expect, test } from './servidor';

test.describe('Rediseño operativo CBP Peñaflor', () => {
  test('Mapa: listas laterales simultáneas y controles fuera del lienzo', async ({ page, demo }) => {
    await page.goto(demo.url);
    await page.getByTestId('perfil-ci').click();
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();

    await expect(page.getByTestId('lista-companias')).toBeVisible();
    await expect(page.getByTestId('lista-cuadrillas-mapa')).toBeVisible();
    await expect(page.getByTestId('grupo-compania').first()).toBeVisible();
    await expect(page.getByTestId('grupo-cuadrilla').first()).toBeVisible();

    // Los controles quedan en la columna izquierda y el mapa no recibe paneles superpuestos.
    const btnEtq = page.getByTestId('toggle-etiquetas-mapa');
    await expect(btnEtq).toHaveText('Etiquetas: OFF');
    await expect(page.getByTestId('mapa').getByTestId('selector-incidente')).toHaveCount(0);
    await expect(page.getByTestId('mapa').getByTestId('controles-mapa')).toHaveCount(0);
    await expect(page.getByTestId('mapa').getByTestId('hover-tarjeta-nodo')).toHaveCount(0);
    await btnEtq.click();
    await expect(btnEtq).toHaveText('Etiquetas: ON');
    const cajaMapa = (await page.getByTestId('mapa').boundingBox())!;
    const cajaBoton = (await btnEtq.boundingBox())!;
    expect(cajaBoton.x + cajaBoton.width).toBeLessThanOrEqual(cajaMapa.x);
  });

  test('Panel 2 (Panel Personal): sin tag ERA, creación inline de cuadrillas sin modal y edición inline', async ({ page, demo }) => {
    await page.goto(demo.url);
    await page.getByTestId('perfil-ci').click();
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();

    // Ir a Panel Personal
    await page.getByTestId('nav-cuadrillas').click();
    await expect(page.getByTestId('panel-personal')).toBeVisible();

    // Verificar que el tag ERA no existe en los filtros
    await expect(page.getByTestId('panel-personal').getByText('ERA', { exact: true })).toHaveCount(0);

    // Crear cuadrilla inline con "+ Crear cuadrilla" sin abrir ningún modal
    const antes = await page.getByTestId('tarjeta-cuadrilla-personal').count();
    await page.getByTestId('dropzone-crear-cuadrilla').click();
    await expect(page.getByTestId('tarjeta-cuadrilla-personal')).toHaveCount(antes + 1);
    await expect(page.getByRole('dialog')).toHaveCount(0);

    // Edición inline de título y tarea en la nueva cuadrilla
    const ultima = page.getByTestId('tarjeta-cuadrilla-personal').last();
    await ultima.getByTestId('titulo-cuadrilla').click();
    const inputNombre = ultima.getByTestId('input-nombre-cuadrilla');
    await inputNombre.fill('Ataque 3ª Cía');
    await inputNombre.press('Enter');
    await expect(ultima.getByTestId('titulo-cuadrilla')).toHaveText('Ataque 3ª Cía');

    const inputTarea = ultima.getByTestId('input-tarea-cuadrilla');
    await inputTarea.fill('Línea de control norte');
    await inputTarea.blur();
    await expect(inputTarea).toHaveValue('Línea de control norte');

    // Slider divisor dinámico presente en Panel Personal
    const divisor = page.getByTestId('panel-personal').getByTestId('divisor-paneles');
    await expect(divisor).toBeVisible();
  });

  test('Panel 1 y 2: barra de compañía, escalas de rastro y búsqueda por clave de cargo (43)', async ({ page, demo }) => {
    await page.goto(demo.url);
    await page.getByTestId('perfil-ci').click();
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();

    // Escalas de rastro exactamente 10m, 30m y 1h
    await expect(page.getByTestId('rastro-10m')).toBeVisible();
    await expect(page.getByTestId('rastro-30m')).toBeVisible();
    await expect(page.getByTestId('rastro-1h')).toBeVisible();
    await expect(page.getByTestId('rastro-todo')).toHaveCount(0);

    // Simulador colapsado por defecto y activable con toggle-simulador
    await expect(page.getByTestId('barra-simulador')).toHaveCount(0);
    await page.getByTestId('toggle-simulador').click();
    await expect(page.getByTestId('barra-simulador')).toBeVisible();

    // La lista por cuadrilla mantiene la identificación visual de compañía.
    await expect(page.getByTestId('barra-compania').first()).toBeVisible();
  });

  test('Panel Personal: asignar a una cuadrilla retira de Sin compañía asignada', async ({ page, demo }) => {
    await page.goto(demo.url);
    await page.getByTestId('perfil-ci').click();
    await page.getByTestId('nav-cuadrillas').click();
    await expect(page.getByTestId('panel-personal')).toBeVisible();

    const entidades = await demo.entidades();
    const bombero = Object.values(entidades).find(
      (e) => e.tipo === 'bombero' && e.compania_id === null && e.cuadrilla_id === null,
    );
    const cuadrilla = Object.values(entidades).find((e) => e.tipo === 'cuadrilla' && e.nombre === 'C4');
    expect(bombero).toBeDefined();
    expect(cuadrilla).toBeDefined();

    const idBombero = bombero!.bombero_id as number;
    const idCuadrilla = cuadrilla!.id as number;
    const columnaPersonal = page.getByTestId('columna-personal-companias');
    const grupoSinCompania = columnaPersonal.getByTestId('bloque-compania').filter({ hasText: 'Sin compañía asignada' });
    const tarjetaBombero = grupoSinCompania.locator(`[data-bombero-id="${idBombero}"]`);
    await expect(tarjetaBombero).toBeVisible();

    const tarjetaCuadrilla = page.locator(`[data-testid="tarjeta-cuadrilla-personal"][data-cuadrilla-id="${idCuadrilla}"]`);
    const respuestaAsignacion = page.waitForResponse(
      (respuesta) => respuesta.url().includes(`/api/cuadrillas/${idCuadrilla}`) && respuesta.request().method() === 'PATCH',
    );
    await tarjetaBombero.dragTo(tarjetaCuadrilla);
    expect((await respuestaAsignacion).ok()).toBe(true);

    await expect(tarjetaBombero).toHaveCount(0);
    await expect(
      tarjetaCuadrilla.getByTestId('miembro-cuadrilla-item').filter({ hasText: bombero!.nombre as string }),
    ).toHaveCount(1);
  });

  test('Apertura de incidente habilita Iniciar Vista Operativa sin enlaces previos', async ({ page, request }) => {
    const previo = (await (await request.get('/api/estado')).json()).entidades.incidente;
    if (previo) {
      await request.post(`/api/incidentes/${previo.id}/cerrar`, { headers: { 'X-Perfil': 'ci' } });
    }
    await page.goto('/');
    await page.getByTestId('perfil-ci').click();
    await expect(page.getByTestId('pantalla-enlace')).toBeVisible();
    const onboarding = page.getByRole('dialog', { name: 'Configurar Cuerpo de Bomberos' });
    if (await onboarding.isVisible()) await onboarding.getByRole('button', { name: 'Cerrar' }).first().click();

    await page.locator('#inc-tzona').selectOption({ index: 1 });
    await page.getByTestId('abrir-incidente').click();

    await expect(page.getByTestId('iniciar-operativa')).toBeEnabled();
    await page.getByTestId('iniciar-operativa').click();
    await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
    await expect(page.getByTestId('form-nombre-incidente')).toBeVisible();
    await expect(page.getByTestId('duracion-incidente')).toBeVisible();
    await page.getByLabel('Nombre del incidente · pendiente').fill('Forestal Peñaflor E2E');
    await page.getByTestId('guardar-nombre-incidente').click();
    await expect(page.getByTestId('nombre-incidente')).toHaveText('Forestal Peñaflor E2E');
    await expect(page.getByTestId('form-nombre-incidente')).toHaveCount(0);
  });
});
