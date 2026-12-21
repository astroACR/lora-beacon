import { entrar, expect, puertoLibre, ServidorDemo, test } from './servidor';

// P9b (D113, C-016, C-051): con --lan el laptop también usa el token del PM. La interfaz local lo
// recibe sola en /api/version y opera igual; una petición sin token, aun desde el laptop, recibe 401.
test('test_d113_laptop_con_lan_carga_el_token_solo', async ({ page }) => {
  const s = new ServidorDemo(await puertoLibre(), undefined, true);
  await s.arrancar();
  try {
    expect((await fetch(`${s.url}/api/estado`)).status).toBe(401);
    expect((await fetch(`${s.url}/api/token-pm/rotar`, { method: 'POST', headers: { 'X-Perfil': 'ci' } })).status).toBe(401);

    await entrar(page, s.url);
    await expect(page.getByTestId('fila-bombero').first()).toBeVisible();
    await expect(page.getByTestId('banner-contabilidad-detenida')).toBeHidden();
    const token = await page.evaluate(async () => (await (await fetch('/api/version')).json()).token_pm as string);
    expect(token).toBeTruthy();
    expect((await fetch(`${s.url}/api/estado`, { headers: { 'X-Token-PM': token } })).status).toBe(200);
  } finally {
    await s.detener();
    await s.limpiar();
  }
});
