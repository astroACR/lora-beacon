# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: web/tests/redisenio-cbp.spec.ts >> Rediseño operativo CBP Peñaflor >> Apertura de incidente habilita Iniciar Vista Operativa sin enlaces previos
- Location: web/tests/redisenio-cbp.spec.ts:99:3

# Error details

```
TypeError: apiRequestContext.get: Invalid URL
```

# Test source

```ts
  1   | import { expect, test } from './servidor';
  2   | 
  3   | test.describe('Rediseño operativo CBP Peñaflor', () => {
  4   |   test('Panel 1: switch Compañía/Cuadrilla, toggle de etiquetas y hover tarjeta en mapa', async ({ page, demo }) => {
  5   |     await page.goto(demo.url);
  6   |     await page.getByTestId('perfil-ci').click();
  7   |     await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  8   | 
  9   |     // Switch [ Por Compañía | Por Cuadrilla ] por defecto en Por Compañía
  10  |     await expect(page.getByTestId('tab-por-compania')).toHaveAttribute('aria-selected', 'true');
  11  |     await expect(page.getByTestId('grupo-compania').first()).toBeVisible();
  12  | 
  13  |     // Cambiar a Por Cuadrilla y volver a Por Compañía
  14  |     await page.getByTestId('tab-por-cuadrilla').click();
  15  |     await expect(page.getByTestId('tab-por-cuadrilla')).toHaveAttribute('aria-selected', 'true');
  16  |     await expect(page.getByTestId('grupo-cuadrilla').first()).toBeVisible();
  17  | 
  18  |     await page.getByTestId('tab-por-compania').click();
  19  |     await expect(page.getByTestId('tab-por-compania')).toHaveAttribute('aria-selected', 'true');
  20  | 
  21  |     // Toggle de etiquetas en el mapa
  22  |     const btnEtq = page.getByTestId('toggle-etiquetas-mapa');
  23  |     await expect(btnEtq).toHaveText('Etiquetas: OFF');
  24  |     await btnEtq.click();
  25  |     await expect(btnEtq).toHaveText('Etiquetas: ON');
  26  | 
  27  |     // Hover sobre un marcador no oficial muestra su tarjeta flotante
  28  |     const marcador = page.locator('[data-marcador^="bombero:"]').first();
  29  |     await marcador.hover();
  30  |     await expect(page.getByTestId('hover-tarjeta-nodo')).toBeVisible();
  31  |   });
  32  | 
  33  |   test('Panel 2 (Panel Personal): sin tag ERA, creación inline de cuadrillas sin modal y edición inline', async ({ page, demo }) => {
  34  |     await page.goto(demo.url);
  35  |     await page.getByTestId('perfil-ci').click();
  36  |     await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  37  | 
  38  |     // Ir a Panel Personal
  39  |     await page.getByTestId('nav-cuadrillas').click();
  40  |     await expect(page.getByTestId('panel-personal')).toBeVisible();
  41  | 
  42  |     // Verificar que el tag ERA no existe en los filtros
  43  |     await expect(page.getByTestId('panel-personal').getByText('ERA', { exact: true })).toHaveCount(0);
  44  | 
  45  |     // Crear cuadrilla inline con "+ Crear cuadrilla" sin abrir ningún modal
  46  |     const antes = await page.getByTestId('tarjeta-cuadrilla-personal').count();
  47  |     await page.getByTestId('dropzone-crear-cuadrilla').click();
  48  |     await expect(page.getByTestId('tarjeta-cuadrilla-personal')).toHaveCount(antes + 1);
  49  |     await expect(page.getByRole('dialog')).toHaveCount(0);
  50  | 
  51  |     // Edición inline de título y tarea en la nueva cuadrilla
  52  |     const ultima = page.getByTestId('tarjeta-cuadrilla-personal').last();
  53  |     await ultima.getByTestId('titulo-cuadrilla').click();
  54  |     const inputNombre = ultima.getByTestId('input-nombre-cuadrilla');
  55  |     await inputNombre.fill('Ataque 3ª Cía');
  56  |     await inputNombre.press('Enter');
  57  |     await expect(ultima.getByTestId('titulo-cuadrilla')).toHaveText('Ataque 3ª Cía');
  58  | 
  59  |     const inputTarea = ultima.getByTestId('input-tarea-cuadrilla');
  60  |     await inputTarea.fill('Línea de control norte');
  61  |     await inputTarea.blur();
  62  |     await expect(inputTarea).toHaveValue('Línea de control norte');
  63  |   });
  64  | 
  65  |   test('Panel Personal: asignar a una cuadrilla retira de Sin compañía asignada', async ({ page, demo }) => {
  66  |     await page.goto(demo.url);
  67  |     await page.getByTestId('perfil-ci').click();
  68  |     await page.getByTestId('nav-cuadrillas').click();
  69  |     await expect(page.getByTestId('panel-personal')).toBeVisible();
  70  | 
  71  |     const entidades = await demo.entidades();
  72  |     const bombero = Object.values(entidades).find(
  73  |       (e) => e.tipo === 'bombero' && e.compania_id === null && e.cuadrilla_id === null,
  74  |     );
  75  |     const cuadrilla = Object.values(entidades).find((e) => e.tipo === 'cuadrilla' && e.nombre === 'C4');
  76  |     expect(bombero).toBeDefined();
  77  |     expect(cuadrilla).toBeDefined();
  78  | 
  79  |     const idBombero = bombero!.bombero_id as number;
  80  |     const idCuadrilla = cuadrilla!.id as number;
  81  |     const columnaPersonal = page.getByTestId('columna-personal-companias');
  82  |     const grupoSinCompania = columnaPersonal.getByTestId('bloque-compania').filter({ hasText: 'Sin compañía asignada' });
  83  |     const tarjetaBombero = grupoSinCompania.locator(`[data-bombero-id="${idBombero}"]`);
  84  |     await expect(tarjetaBombero).toBeVisible();
  85  | 
  86  |     const tarjetaCuadrilla = page.locator(`[data-testid="tarjeta-cuadrilla-personal"][data-cuadrilla-id="${idCuadrilla}"]`);
  87  |     const respuestaAsignacion = page.waitForResponse(
  88  |       (respuesta) => respuesta.url().includes(`/api/cuadrillas/${idCuadrilla}`) && respuesta.request().method() === 'PATCH',
  89  |     );
  90  |     await tarjetaBombero.dragTo(tarjetaCuadrilla);
  91  |     expect((await respuestaAsignacion).ok()).toBe(true);
  92  | 
  93  |     await expect(tarjetaBombero).toHaveCount(0);
  94  |     await expect(
  95  |       tarjetaCuadrilla.getByTestId('miembro-cuadrilla-item').filter({ hasText: bombero!.nombre as string }),
  96  |     ).toHaveCount(1);
  97  |   });
  98  | 
  99  |   test('Apertura de incidente habilita Iniciar Vista Operativa sin enlaces previos', async ({ page, request }) => {
> 100 |     const previo = (await (await request.get('/api/estado')).json()).entidades.incidente;
      |                                          ^ TypeError: apiRequestContext.get: Invalid URL
  101 |     if (previo) {
  102 |       await request.post(`/api/incidentes/${previo.id}/cerrar`, { headers: { 'X-Perfil': 'ci' } });
  103 |     }
  104 |     await page.goto('/');
  105 |     await page.getByTestId('perfil-ci').click();
  106 |     await expect(page.getByTestId('pantalla-enlace')).toBeVisible();
  107 | 
  108 |     await page.locator('#inc-nombre').fill('Forestal Peñaflor E2E');
  109 |     await page.locator('#inc-tzona').selectOption({ index: 1 });
  110 |     await page.getByTestId('abrir-incidente').click();
  111 | 
  112 |     await expect(page.getByTestId('iniciar-operativa')).toBeEnabled();
  113 |     await page.getByTestId('iniciar-operativa').click();
  114 |     await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  115 |   });
  116 | });
  117 | 
```