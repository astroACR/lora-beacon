// Geometría del mapa de grilla (sin mapa de la zona, SW-UI-04): las posiciones ya vienen en UTM desde
// el servidor (D36), así que la grilla es un plano en metros, sin proyección. Sobre el mapa
// topográfico (P6), la grilla usa los mismos pasos (Mapa.svelte).

import type { Utm } from '../api/tipos';

// Extensión mínima que se muestra (m): con una sola posición, el mapa no se acerca de más.
const EXTENSION_MINIMA_M = 300;
// Margen alrededor de las posiciones, como fracción de su extensión.
const MARGEN = 0.12;
// Pasos de grilla posibles (m) y separación mínima entre líneas (px).
const PASOS_M = [10, 20, 50, 100, 200, 250, 500, 1000, 2000, 5000, 10000, 20000, 50000];
const SEPARACION_MINIMA_PX = 80;

/** Paso de la grilla (m) para una escala dada (px por metro). */
export function pasoGrilla(escala: number): number {
  return PASOS_M.find((p) => p * escala >= SEPARACION_MINIMA_PX) ?? PASOS_M[PASOS_M.length - 1];
}
// Espacio libre (px) arriba para los rótulos superpuestos y a los lados para los nombres.
const RESERVA = { arriba: 44, abajo: 18, lados: 36 };

export interface Vista {
  x: (este: number) => number;
  y: (norte: number) => number;
  eDesdeX: (px: number) => number;
  nDesdeY: (py: number) => number;
  paso: number; // m entre líneas de la grilla
  pasoPx: number;
  lineasE: number[];
  lineasN: number[];
}

export function calcularVista(puntos: Utm[], ancho: number, alto: number): Vista | null {
  if (!puntos.length || ancho < 40 || alto < 40) return null;
  const es = puntos.map((p) => p.este);
  const ns = puntos.map((p) => p.norte);
  const [minE, maxE, minN, maxN] = [Math.min(...es), Math.max(...es), Math.min(...ns), Math.max(...ns)];
  const extE = Math.max(maxE - minE, EXTENSION_MINIMA_M) * (1 + 2 * MARGEN);
  const extN = Math.max(maxN - minN, EXTENSION_MINIMA_M) * (1 + 2 * MARGEN);
  const cE = (minE + maxE) / 2;
  const cN = (minN + maxN) / 2;
  const util = { ancho: ancho - 2 * RESERVA.lados, alto: alto - RESERVA.arriba - RESERVA.abajo };
  const escala = Math.min(util.ancho / extE, util.alto / extN); // px por metro
  const cx = ancho / 2;
  const cy = RESERVA.arriba + util.alto / 2;
  const x = (e: number) => cx + (e - cE) * escala;
  const y = (n: number) => cy - (n - cN) * escala;
  const eDesdeX = (px: number) => cE + (px - cx) / escala;
  const nDesdeY = (py: number) => cN - (py - cy) / escala;

  const paso = pasoGrilla(escala);
  const eMin = cE - cx / escala;
  const eMax = cE + (ancho - cx) / escala;
  const nMax = cN + cy / escala;
  const nMin = cN - (alto - cy) / escala;
  const lineas = (desde: number, hasta: number) => {
    const r = [];
    for (let v = Math.ceil(desde / paso) * paso; v <= hasta; v += paso) r.push(v);
    return r;
  };
  return { x, y, eDesdeX, nDesdeY, paso, pasoPx: paso * escala, lineasE: lineas(eMin, eMax), lineasN: lineas(nMin, nMax) };
}

export function textoPaso(m: number): string {
  return m >= 1000 ? `${m / 1000} km` : `${m} m`;
}
