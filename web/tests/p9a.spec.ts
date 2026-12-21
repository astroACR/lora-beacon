import { entrar, expect, test } from './servidor';

// P9a (C-001, D104): si el servidor no puede escribir en la BD, las pantallas muestran "contabilidad
// detenida" en ≤ 5 s y el banner se va solo cuando el procesador se recupera, sin perder eventos.
test('test_d104_banner_contabilidad_detenida_y_recuperacion', async ({ page, demo }) => {
  await entrar(page, demo.url);
  const banner = page.getByTestId('banner-contabilidad-detenida');
  await expect(banner).toBeHidden();

  await demo.bloquearEscritura(12);
  // El procesador queda esperando a SQLite (busy_timeout 5 s) y después con eventos pendientes. Se da
  // por detenido a los 3 s sin una vuelta limpia y el pulso llega cada 2 s: el aviso sale en ≤ 5 s
  // desde que se detiene (el bloqueo empieza a frenarlo con el primer paquete que intenta guardar).
  await expect(banner).toBeVisible({ timeout: 10_000 });
  await expect(banner).toContainText('CONTABILIDAD DETENIDA');

  await expect(banner).toBeHidden({ timeout: 25_000 });
  const salud = await (await fetch(`${demo.url}/api/salud`)).json();
  expect(salud.procesador.activo).toBe(true);
  expect(salud.procesador.pendientes).toBe(0);
  expect(salud.procesador.descartados_bd).toBe(0);
});
