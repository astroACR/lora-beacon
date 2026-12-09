// Formatos de la maqueta y geometría para mostrar (no para calcular estados).

import type { Perfil, Pista, Utm } from './api/tipos';
import { ETIQUETA_PERFIL } from './stores/sesion.svelte';

/** Tiempo desplegado o transcurrido: "3 h 05". */
export function duracion(seg: number | null): string {
  if (seg === null || seg <= 0) return '—';
  const h = Math.floor(seg / 3600);
  const m = Math.floor((seg % 3600) / 60);
  return `${h} h ${String(m).padStart(2, '0')}`;
}

/** Antigüedad: "25 s" o "4 min". */
export function edad(seg: number | null): string {
  if (seg === null) return '—';
  if (seg < 60) return `${seg} s`;
  return `${Math.floor(seg / 60)} min`;
}

/** Hora de reloj (HH:MM) en la hora local del servidor, que viene en el texto ISO. */
export function horaServidor(iso: string | null | undefined): string {
  return iso && iso.length >= 16 ? iso.slice(11, 16) : '—';
}

/** Hora de reloj con segundos (HH:MM:SS) en la hora local del servidor. */
export function horaServidorSeg(iso: string | null | undefined): string {
  return iso && iso.length >= 19 ? iso.slice(11, 19) : '—';
}

/** Fecha (DD/MM) y hora local (HH:MM) a partir de epoch ms del reloj sincronizado. */
export function fechaHoraLocal(ms: number): { hora: string; fecha: string } {
  const d = new Date(ms);
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  const mo = String(d.getMonth() + 1).padStart(2, '0');
  return { hora: `${hh}:${mm}`, fecha: `${dd}/${mo}` };
}

function luminanciaHex(hex: string | null | undefined): number {
  if (!hex || !/^#[0-9a-fA-F]{6}$/.test(hex)) return 0;
  const ch = [1, 3, 5].map((i) => {
    const v = parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
}

/** Texto de máximo contraste (WCAG) sobre un color hexadecimal de compañía/cuerpo. */
export function textoSobreHex(hex: string | null | undefined): '#0A0A0A' | '#FFFFFF' {
  return luminanciaHex(hex) > 0.186 ? '#0A0A0A' : '#FFFFFF';
}

/** Fondo de chip interno legible sobre encabezado de compañía/cuerpo. */
export function chipSobreHex(hex: string | null | undefined): string {
  return textoSobreHex(hex) === '#0A0A0A' ? 'rgba(10, 10, 10, 0.14)' : 'rgba(0, 0, 0, 0.30)';
}

/** UTM WGS-84 como se dicta por radio (D36): "19H 345210 E 6312480 N". Los dígitos esperan al GTO. */
export function textoUtm(u: Utm): string {
  return `${u.zona}${u.letra} ${Math.round(u.este)} E ${Math.round(u.norte)} N`;
}

const RUMBOS = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'];

/** Distancia (m) y rumbo de 8 puntos entre dos UTM de la misma zona (plano: distancias cortas). */
export function distanciaRumbo(desde: Utm, hasta: Utm): { metros: number; rumbo: string } {
  const de = hasta.este - desde.este;
  const dn = hasta.norte - desde.norte;
  const angulo = ((Math.atan2(de, dn) * 180) / Math.PI + 360) % 360;
  return { metros: Math.round(Math.hypot(de, dn)), rumbo: RUMBOS[Math.round(angulo / 45) % 8] };
}

export function distancia(a: Utm, b: Utm): number {
  return Math.hypot(a.este - b.este, a.norte - b.norte);
}

export function etiquetaPerfil(p: Perfil | null | undefined): string {
  return p ? ETIQUETA_PERFIL[p] : '—';
}

/** T_zona en horas: "3 h" o "2 h 30". */
export function horasMin(min: number): string {
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m === 0 ? `${h} h` : `${h} h ${String(m).padStart(2, '0')}`;
}

/** Pista automática de un nodo no identificado (D77), como en el protocolo: "LB-06 (N. Silva) dejó
 *  de reportar 40 s antes de que apareciera !0badcafe, a 30 m". Sugiere; no decide. */
export function textoPista(p: Pista, nodeId: string): string {
  const quien = p.nombre ? `${p.dispositivo_id} (${p.nombre})` : p.dispositivo_id;
  const donde = p.distancia_m === null ? '' : `, a ${p.distancia_m} m`;
  return `${quien} dejó de reportar ${edad(p.segundos_antes)} antes de que apareciera ${nodeId}${donde}`;
}
