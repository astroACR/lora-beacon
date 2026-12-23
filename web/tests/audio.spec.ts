// SW-UI-09 y D45 (A20): el beep suena en el primer mayday tras elegir el perfil; al recargar, la
// interfaz vuelve directo a la operativa (SW-UI-08) con el chip "Activar sonido", y el beep suena
// tras tocarlo. Se espía la Web Audio API del navegador: cada oscilador que arranca queda anotado
// con su primera frecuencia (880 Hz mayday, 620 Hz cancelación, 660 Hz desbloqueo).

import { entrar, espiarAudio, expect, sonidos, test } from './servidor';

const MAYDAY_HZ = 880;
const CANCELACION_HZ = 620;

test('test_sw_ui_09_d45_beep_tras_el_perfil_y_con_el_chip_tras_recargar', async ({ page, demo }) => {
  await espiarAudio(page);

  // Antes de elegir el perfil no hay gesto: nada suena aunque el mayday de J. Soto esté activo.
  await page.goto(demo.url);
  await expect(page.getByTestId('banner-mayday')).toHaveCount(1);
  expect(await sonidos(page, MAYDAY_HZ)).toBe(0);

  // Elegir el perfil desbloquea el audio: el beep del mayday activo suena de inmediato.
  await page.getByTestId('perfil-ci').click();
  await expect.poll(() => sonidos(page, MAYDAY_HZ), { timeout: 2_000 }).toBeGreaterThanOrEqual(1);
  await expect.poll(() => page.evaluate(() => (window as unknown as { __ctx?: AudioContext }).__ctx?.state)).toBe('running');
  await expect(page.getByTestId('activar-sonido')).toHaveCount(0);

  // Un mayday nuevo suena al llegar, sin esperar el siguiente ciclo del beep.
  const antes = await sonidos(page, MAYDAY_HZ);
  await demo.demo('mayday/LB-02');
  await expect(page.getByTestId('banner-mayday')).toHaveCount(2);
  await expect.poll(() => sonidos(page, MAYDAY_HZ), { timeout: 1_500 }).toBeGreaterThan(antes);

  // La cancelación del bombero tiene su propio patrón.
  await demo.demo('cancelar/LB-02');
  await expect.poll(() => sonidos(page, CANCELACION_HZ), { timeout: 3_000 }).toBe(1);

  // Recargar: el perfil sigue en la sesión, vuelve directo a la operativa y pide activar el sonido.
  await page.reload();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  const chip = page.getByTestId('activar-sonido');
  await expect(chip).toBeVisible();
  await page.waitForTimeout(3_500); // más que el intervalo del beep (3,2 s): sin gesto no suena
  expect(await sonidos(page, MAYDAY_HZ)).toBe(0);

  await chip.click();
  await expect.poll(() => sonidos(page, MAYDAY_HZ), { timeout: 2_000 }).toBeGreaterThanOrEqual(1);
  await expect(chip).toHaveCount(0);
});

test('test_sw_ui_08_recarga_con_incidente_abierto_va_directo_a_la_operativa', async ({ page, demo }) => {
  await entrar(page, demo.url, 'ayudante_general');
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await page.reload();
  await expect(page.getByTestId('pantalla-operativa')).toBeVisible();
  await expect(page.getByTestId('pantalla-perfil')).toHaveCount(0);
  await expect(page.getByTestId('fila-bombero')).toHaveCount(20);
  await expect(page.getByRole('button', { name: /Perfil: Ayudante general/ })).toBeVisible();
});
