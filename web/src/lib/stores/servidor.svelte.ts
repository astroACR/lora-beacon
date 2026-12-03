// Estado que entrega el servidor: la foto de GET /api/estado y los cambios por SSE con su seq (B4).
//
// * La interfaz no calcula estados (SW-CON-03): solo guarda las entidades tal como llegan.
// * Reloj: cada mensaje trae la hora del servidor (`ahora`). Las antigüedades se calculan contra esa
//   hora, avanzada con el reloj monotónico del navegador entre mensajes, así no dependen de que el
//   reloj de la tablet coincida con el de la laptop.
// * SIS-INT-04 (A24): si no llega ningún mensaje en 2 pulsos (`pulso_sse_s` ≤ 2 s, así que ≤ 4 s) o
//   el SSE se corta, la interfaz pasa a "sin conexión con el servidor" y marca los datos como
//   antiguos. Al volver, el SSE retoma con Last-Event-ID (o ?desde=) y trae lo pendiente o la foto.

import { obtener, url } from '../api/cliente';
import type { Cambios, Entidad, EventoPantallas, Foto, Parametros, Pulso, RespuestaEstado, RolPantalla } from '../api/tipos';

// Pulsos que se toleran sin mensajes antes de avisar. Con pulso_sse_s ≤ 2 s (config.py), el aviso
// sale en ≤ 4 s más un tick, dentro de los 5 s de SIS-INT-04.
const PULSOS_TOLERADOS = 2;
// Cada cuánto se revisa la conexión y avanza el reloj mostrado.
const TICK_MS = 250;
// Espera entre reintentos cuando el navegador da por perdido el SSE o falla GET /api/estado.
const REINTENTO_MS = 1000;

export type Conexion = 'conectando' | 'conectado' | 'sin_conexion';

export const servidor = $state({
  cargado: false,
  demo: false,
  parametros: null as Parametros | null,
  instancia: '',
  seq: 0,
  entidades: {} as Record<string, Entidad>,
  pantallasSecundarias: 0,
  conexion: 'conectando' as Conexion,
  // Hora del servidor (ms) del último mensaje recibido: "hace X s" del aviso de SIS-INT-04.
  ultimoMensaje: 0,
});

// Hora del servidor estimada, en ms, redondeada al segundo: lo que se muestra cambia una vez por segundo.
export const reloj = $state({ ahora: 0 });

let base = { servidorMs: 0, localMs: 0 };
let ultimoLocal = 0;
let fuente: EventSource | null = null;
let reintento: ReturnType<typeof setTimeout> | null = null;
let tick: ReturnType<typeof setInterval> | null = null;
let recargando = false;
let rolFlujo: RolPantalla = 'principal';

function ahoraEstimado(): number {
  return base.servidorMs + (performance.now() - base.localMs);
}

function sincronizar(ahora: string | null | undefined): void {
  const ms = ahora ? Date.parse(ahora) : NaN;
  if (!Number.isNaN(ms)) base = { servidorMs: ms, localMs: performance.now() };
  ultimoLocal = performance.now();
  servidor.ultimoMensaje = Math.round(ahoraEstimado());
  servidor.conexion = 'conectado';
  avanzar();
}

function avanzar(): void {
  reloj.ahora = Math.floor(ahoraEstimado() / 1000) * 1000;
  const umbral = PULSOS_TOLERADOS * (servidor.parametros?.pulso_sse_s ?? 2) * 1000;
  if (servidor.conexion === 'conectado' && performance.now() - ultimoLocal > umbral) {
    servidor.conexion = 'sin_conexion';
  }
}

function aplicarFoto(f: Foto): void {
  servidor.instancia = f.instancia;
  servidor.seq = f.seq;
  servidor.entidades = f.entidades;
  sincronizar(f.ahora);
}

async function cargarEstado(): Promise<boolean> {
  if (recargando) return false;
  recargando = true;
  try {
    const e = await obtener<RespuestaEstado>('/api/estado');
    servidor.demo = e.demo;
    servidor.parametros = e.parametros;
    servidor.pantallasSecundarias = e.pantallas_secundarias ?? 0;
    aplicarFoto(e);
    servidor.cargado = true;
    return true;
  } catch {
    perder();
    return false;
  } finally {
    recargando = false;
  }
}

function perder(): void {
  if (servidor.conexion !== 'sin_conexion') servidor.conexion = 'sin_conexion';
}

function ultimoId(): string {
  return `${servidor.instancia}:${servidor.seq}`;
}

function abrirFlujo(): void {
  fuente?.close();
  // Un EventSource nuevo no manda Last-Event-ID: el último id va en ?desde=. Los reintentos
  // automáticos del navegador sí lo mandan, y el servidor lo prefiere.
  const es = new EventSource(url(`/api/eventos?desde=${encodeURIComponent(ultimoId())}&pantalla=${rolFlujo}`));
  fuente = es;
  es.addEventListener('foto', (m) => {
    const f = JSON.parse((m as MessageEvent).data) as Foto;
    const otraInstancia = f.instancia !== servidor.instancia;
    aplicarFoto(f);
    // El servidor se reinició: sus parámetros o el modo demo pueden haber cambiado.
    if (otraInstancia) void cargarEstado();
  });
  es.addEventListener('cambios', (m) => {
    const c = JSON.parse((m as MessageEvent).data) as Cambios;
    if (c.instancia !== servidor.instancia || c.seq > servidor.seq + 1) {
      void cargarEstado(); // otra instancia o un hueco: se pide la foto completa
      return;
    }
    if (c.seq <= servidor.seq) return; // ya aplicado
    for (const [clave, entidad] of Object.entries(c.upsert)) servidor.entidades[clave] = entidad;
    for (const clave of c.quitar) delete servidor.entidades[clave];
    servidor.seq = c.seq;
    sincronizar(c.ahora);
  });
  es.addEventListener('pantallas', (m) => {
    const ev = JSON.parse((m as MessageEvent).data) as EventoPantallas;
    servidor.pantallasSecundarias = ev.pantallas_secundarias;
  });
  es.addEventListener('pulso', (m) => {
    const p = JSON.parse((m as MessageEvent).data) as Pulso;
    if (typeof p.pantallas_secundarias === 'number') {
      servidor.pantallasSecundarias = p.pantallas_secundarias;
    }
    // El pulso puede adelantarse a un cambio que ya viene en camino: solo si sigue faltando un
    // momento después se pide la foto completa.
    if (p.instancia === servidor.instancia && p.seq > servidor.seq) {
      setTimeout(() => {
        if (p.instancia === servidor.instancia && p.seq > servidor.seq) void cargarEstado();
      }, REINTENTO_MS);
    }
    sincronizar(p.salud?.ahora);
  });
  es.onerror = () => {
    perder();
    if (es.readyState === EventSource.CLOSED) {
      // El navegador dejó de reintentar (por ejemplo, una respuesta que no es SSE): se reabre a mano.
      programarReintento();
    }
  };
}

function programarReintento(): void {
  if (reintento) return;
  reintento = setTimeout(async () => {
    reintento = null;
    if (!servidor.cargado && !(await cargarEstado())) {
      programarReintento();
      return;
    }
    abrirFlujo();
  }, REINTENTO_MS);
}

export async function conectar(rol: RolPantalla = 'principal'): Promise<void> {
  rolFlujo = rol;
  if (tick) return;
  tick = setInterval(avanzar, TICK_MS);
  if (await cargarEstado()) abrirFlujo();
  else programarReintento();
}

export function sincronizarRolSSE(rol: RolPantalla): void {
  if (rol === rolFlujo) return;
  rolFlujo = rol;
  if (servidor.cargado) abrirFlujo();
}

export function segundosDesde(iso: string | null | undefined, ahora: number = reloj.ahora): number | null {
  if (!iso) return null;
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? null : Math.max(0, Math.floor((ahora - ms) / 1000));
}
