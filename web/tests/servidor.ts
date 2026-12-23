// Servidores reales para las pruebas: cada prueba que cambia el estado levanta su propio servidor en
// modo demo (DATOS SIMULADOS), con su BD data/demo-pw-<puerto>.db, así las pruebas corren en
// paralelo sin pisarse ni tocar data/demo.db. El servidor sin --demo lo levanta playwright.config.ts.

import { type ChildProcess, spawn, spawnSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { type AddressInfo, createServer } from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, type Page, test as base } from '@playwright/test';

const WEB = path.resolve(fileURLToPath(new URL('..', import.meta.url)));
const SERVER = path.resolve(WEB, '../server');
const DATA = path.resolve(WEB, '../data');
// C-059: lo que no tiene por qué estar en data/ (mapas sintéticos, carpeta sin mapas) va a una carpeta
// temporal. Las BD del modo demo sí quedan en data/: el servidor solo acepta data/demo-<nombre>.db.
export const TEMP_PW = path.join(tmpdir(), 'lora-beacon-pw');
mkdirSync(TEMP_PW, { recursive: true });
// Sin --mapas, el servidor usaría maps/ (los mapas reales de la máquina, si hay): las pruebas usan una
// carpeta que no existe, así el mapa queda en la grilla UTM salvo en las pruebas de P6, que piden la
// suya (mapa sintético de scripts/mapa_sintetico.py).
export const SIN_MAPAS = path.join(TEMP_PW, 'sin-mapas');
const ESPERA_ARRANQUE_MS = 60_000;

export async function puertoLibre(): Promise<number> {
  return new Promise((ok, mal) => {
    const s = createServer();
    s.on('error', mal);
    s.listen(0, '127.0.0.1', () => {
      const { port } = s.address() as AddressInfo;
      s.close(() => ok(port));
    });
  });
}

async function esperarListo(url: string): Promise<void> {
  const limite = Date.now() + ESPERA_ARRANQUE_MS;
  while (Date.now() < limite) {
    try {
      // /api/version responde también con --lan, donde el resto de /api/* pide el token (D113).
      if ((await fetch(`${url}/api/version`)).ok) return;
    } catch {
      // todavía no escucha
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error(`el servidor ${url} no arrancó en ${ESPERA_ARRANQUE_MS} ms`);
}

export class ServidorDemo {
  readonly url: string;
  private proc: ChildProcess | null = null;
  private readonly bd: string;

  constructor(
    readonly puerto: number,
    private readonly mapas = SIN_MAPAS,
    private readonly lan = false,
    private readonly conDemo = true,
  ) {
    this.url = `http://127.0.0.1:${puerto}`;
    // Sin --demo la BD puede ir a la carpeta temporal (C-059); el modo demo solo acepta data/demo-*.db.
    this.bd = conDemo ? path.join(DATA, `demo-pw-${puerto}.db`) : path.join(TEMP_PW, `real-pw-${puerto}.db`);
  }

  async arrancar(): Promise<void> {
    // --no-sync: el entorno ya lo sincronizó el webServer de playwright.config.ts.
    const args = ['run', '--no-sync', '--offline', '--project', SERVER, 'lora-beacon', ...(this.conDemo ? ['--demo'] : []), '--bd', this.bd, '--puerto', String(this.puerto), '--mapas', this.mapas];
    if (this.lan) args.push('--lan');
    this.proc = spawn('uv', args, { cwd: WEB, stdio: 'ignore', detached: process.platform !== 'win32' });
    await esperarListo(this.url);
  }

  /** Toma la BD con BEGIN EXCLUSIVE durante `segundos` desde otro proceso: el servidor no puede
   *  escribir (SQLite "database is locked"), como un disco o un bloqueo externo (P9a, C-001). */
  bloquearEscritura(segundos: number): Promise<void> {
    const codigo =
      'import sqlite3, sys, time; c = sqlite3.connect(sys.argv[1], isolation_level=None); ' +
      'c.execute("BEGIN EXCLUSIVE"); print("ok", flush=True); time.sleep(float(sys.argv[2])); c.execute("ROLLBACK")';
    const p = spawn('uv', ['run', '--no-sync', '--offline', '--project', SERVER, 'python', '-c', codigo, this.bd, String(segundos)], {
      cwd: WEB,
      stdio: ['ignore', 'pipe', 'ignore'],
    });
    return new Promise((ok, mal) => {
      p.stdout?.once('data', () => ok());
      p.once('exit', (c) => (c === 0 ? ok() : mal(new Error(`no se pudo bloquear la BD (código ${c})`))));
    });
  }

  /** Mata el proceso de verdad (uv y su python hijo), como un corte del servidor. */
  async detener(): Promise<void> {
    const p = this.proc;
    this.proc = null;
    if (!p || p.exitCode !== null || p.pid === undefined) return;
    const salida = new Promise((r) => p.once('exit', r));
    if (process.platform === 'win32') spawnSync('taskkill', ['/PID', String(p.pid), '/T', '/F']);
    else process.kill(-p.pid, 'SIGKILL');
    await salida;
  }

  /** Borra la BD de la prueba. Windows puede tener el archivo tomado unos instantes tras matar el
   *  proceso: se reintenta; si igual queda, está en data/, ignorada por git. */
  async limpiar(): Promise<void> {
    for (let intento = 0; intento < 20; intento++) {
      try {
        for (const sufijo of ['', '-wal', '-shm', '.servidor.lock']) rmSync(this.bd + sufijo, { force: true });
        return;
      } catch {
        await new Promise((r) => setTimeout(r, 250));
      }
    }
  }

  /** Inyección del simulador (/api/demo/*): no lleva perfil, simula la radio. */
  async demo(ruta: string, cuerpo?: unknown): Promise<Record<string, unknown>> {
    const r = await fetch(`${this.url}/api/demo/${ruta}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
    expect(r.ok, `POST /api/demo/${ruta}: ${r.status}`).toBe(true);
    return r.json();
  }

  /** Acción de un operador por la API, con su perfil (lo que la interfaz hará en P5). */
  async accion(ruta: string, cuerpo?: unknown, perfil = 'ci'): Promise<Response> {
    return fetch(`${this.url}/api/${ruta}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Perfil': perfil },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  }

  async entidades(): Promise<Record<string, Record<string, unknown>>> {
    return (await (await fetch(`${this.url}/api/estado`)).json()).entidades;
  }

  /** Bitácora del incidente abierto: cada acción con hora y perfil (SIS-CON-09, SW-ASG-04). */
  async bitacora(): Promise<{ tipo: string; perfil: string; ts: string; detalle: Record<string, unknown> | null }[]> {
    return (await fetch(`${this.url}/api/bitacora`)).json();
  }

  async bomberoId(nombre: string): Promise<number> {
    const b = Object.values(await this.entidades()).find((e) => e.tipo === 'bombero' && e.nombre === nombre);
    if (!b) throw new Error(`no hay bombero ${nombre}`);
    return b.bombero_id as number;
  }

  async alarmaDe(nombre: string): Promise<number> {
    const a = Object.values(await this.entidades()).find((e) => e.tipo === 'alarma' && e.nombre === nombre);
    if (!a) throw new Error(`no hay alarma de ${nombre}`);
    return a.id as number;
  }
}

export const test = base.extend<{ demo: ServidorDemo }>({
  demo: async ({}, usar) => {
    const s = new ServidorDemo(await puertoLibre());
    await s.arrancar();
    await usar(s);
    await s.detener();
    await s.limpiar();
  },
});

export { expect };

/** Elige el perfil en la pantalla de perfil (desbloquea el audio con ese toque). */
export async function entrar(page: Page, url: string, perfil = 'ci'): Promise<void> {
  await page.goto(url);
  const boton = page.getByTestId(`perfil-${perfil}`);
  await expect(boton).toBeEnabled();
  await boton.click();
}

/** Espía la Web Audio API: cada oscilador que arranca queda anotado con su primera frecuencia
 *  (880 Hz mayday, 620 Hz cancelación, 660 Hz desbloqueo). */
export async function espiarAudio(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { __sonidos: { f: number | null; t: number }[]; __ctx?: AudioContext };
    w.__sonidos = [];
    const Original = window.AudioContext;
    window.AudioContext = class extends Original {
      constructor(opciones?: AudioContextOptions) {
        super(opciones);
        w.__ctx = this;
      }
    };
    const crear = Original.prototype.createOscillator;
    Original.prototype.createOscillator = function (this: AudioContext) {
      const osc = crear.call(this);
      let f: number | null = null;
      const fijar = osc.frequency.setValueAtTime.bind(osc.frequency);
      osc.frequency.setValueAtTime = (v: number, t: number) => {
        f ??= v;
        return fijar(v, t);
      };
      const iniciar = osc.start.bind(osc);
      osc.start = (cuando?: number) => {
        w.__sonidos.push({ f, t: performance.now() });
        return iniciar(cuando);
      };
      return osc;
    };
  });
}

export function sonidos(page: Page, hz: number): Promise<number> {
  return page.evaluate((hz) => (window as unknown as { __sonidos: { f: number }[] }).__sonidos.filter((s) => s.f === hz).length, hz);
}
