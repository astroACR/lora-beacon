// Recorrido de cada bombero durante T_rastro (SIS-UBI-03). La foto inicial la da el servidor
// (GET /api/rastros, que atribuye cada posición a quien tenía el equipo a esa hora, D63); después se
// agrega cada posición nueva que llega por SSE en la entidad del bombero. T_rastro solo limita lo
// dibujado: la ventana se recorta contra la hora del servidor (reloj.ahora), no la del navegador.

import { obtener } from '../api/cliente';
import type { Bombero } from '../api/tipos';
import { aUtm } from '../map/utm';

export interface PuntoRastro {
  t: number; // ms, hora del servidor
  lat: number;
  lon: number;
  e: number; // UTM, para el mapa de grilla
  n: number;
}

interface RespuestaRastros {
  ahora: string;
  t_rastro: string;
  desde: string | null;
  rastros: Record<string, [string, number, number][]>;
}

export const rastros = $state({
  porBombero: {} as Record<number, PuntoRastro[]>,
  ventanaMs: null as number | null, // null: todo el incidente
});

let pedida = '';
let geo = { zona: 19, hemisferio: 'S' };

function punto(t: number, lat: number, lon: number): PuntoRastro {
  const [e, n] = aUtm(lat, lon, geo.zona, geo.hemisferio);
  return { t, lat, lon, e, n };
}

/** Vuelve a pedir el recorrido cuando cambia la clave (servidor, incidente, T_rastro o reconexión). */
export async function cargarRastros(clave: string, zona: number, hemisferio: string): Promise<void> {
  if (pedida === clave) return;
  pedida = clave;
  geo = { zona, hemisferio };
  try {
    const r = await obtener<RespuestaRastros>('/api/rastros');
    if (pedida !== clave) return; // llegó otra petición mientras tanto
    const porBombero: Record<number, PuntoRastro[]> = {};
    for (const [id, puntos] of Object.entries(r.rastros)) {
      porBombero[Number(id)] = puntos.map(([ts, lat, lon]) => punto(Date.parse(ts), lat, lon));
    }
    // Lo que llegó por SSE mientras se pedía la foto se conserva si es más nuevo.
    for (const [id, actuales] of Object.entries(rastros.porBombero)) {
      const lista = (porBombero[Number(id)] ??= []);
      const ultimo = lista.at(-1)?.t ?? -Infinity;
      lista.push(...actuales.filter((p) => p.t > ultimo));
    }
    rastros.porBombero = porBombero;
    rastros.ventanaMs = r.desde ? Date.parse(r.ahora) - Date.parse(r.desde) : null;
  } catch {
    pedida = ''; // sin incidente o sin servidor: se reintenta con la próxima clave
  }
}

/** Agrega la posición actual de cada bombero si es más nueva que el último punto de su recorrido. */
export function agregarPosiciones(bomberos: Bombero[]): void {
  for (const b of bomberos) {
    const p = b.posicion;
    if (!p?.ts) continue; // sin hora no se sabe dónde va en el recorrido (E7)
    const t = Date.parse(p.ts);
    const lista = (rastros.porBombero[b.bombero_id] ??= []);
    const ultimo = lista.at(-1);
    if (!ultimo || t > ultimo.t) lista.push(punto(t, p.lat, p.lon));
  }
}

/** Puntos dentro de la ventana de T_rastro, contada desde la hora del servidor. */
export function visibles(puntos: PuntoRastro[], ahoraMs: number): PuntoRastro[] {
  if (rastros.ventanaMs === null) return puntos;
  const desde = ahoraMs - rastros.ventanaMs;
  let i = 0;
  while (i < puntos.length && puntos[i].t < desde) i++;
  return i ? puntos.slice(i) : puntos;
}

export function olvidarRastros(): void {
  pedida = '';
  rastros.porBombero = {};
}
