// Cliente REST de la API (B4). Toda acción que cambia datos lleva el perfil en X-Perfil
// (SIS-CON-09, SW-ASG-04); el servidor la registra en la bitácora con hora y perfil.

import { plataforma } from '../plataforma';
import type { Perfil } from './tipos';

export class ErrorApi extends Error {
  constructor(
    readonly status: number,
    readonly codigo: string,
    mensaje: string,
    readonly detalle: Record<string, unknown> = {},
  ) {
    super(mensaje);
  }
}

export function url(ruta: string): string {
  return plataforma.urlServidor() + ruta;
}

export function urlConToken(ruta: string): string {
  const base = url(ruta);
  const tok = plataforma.tokenPm();
  if (!tok) return base;
  const sep = base.includes('?') ? '&' : '?';
  return `${base}${sep}token_pm=${encodeURIComponent(tok)}`;
}

async function leer<T>(r: Response): Promise<T> {
  const cuerpo = await r.json().catch(() => null);
  if (!r.ok) {
    const d = cuerpo?.detail;
    if (d && typeof d === 'object' && !Array.isArray(d) && typeof d.codigo === 'string') {
      throw new ErrorApi(r.status, d.codigo, String(d.mensaje ?? d.codigo), d);
    }
    // 422 de FastAPI (cuerpo inválido): una lista de errores de validación.
    throw new ErrorApi(r.status, r.status === 422 ? 'cuerpo_invalido' : 'error', `Error ${r.status} del servidor`);
  }
  return cuerpo as T;
}

export function cabecerasToken(): Record<string, string> {
  const tok = plataforma.tokenPm();
  return tok ? { 'X-Token-PM': tok } : {};
}

export async function obtener<T>(ruta: string): Promise<T> {
  return leer<T>(await fetch(url(ruta), { cache: 'no-store', headers: cabecerasToken() }));
}

export async function accion<T>(perfil: Perfil, metodo: 'POST' | 'PATCH' | 'PUT', ruta: string, cuerpo?: unknown): Promise<T> {
  const r = await fetch(url(ruta), {
    method: metodo,
    headers: { 'Content-Type': 'application/json', 'X-Perfil': perfil, ...cabecerasToken() },
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  });
  return leer<T>(r);
}

/** Sube un `.xlsx` crudo (importar el Cuerpo, D92) con perfil y token (C-040). Un 422 trae el análisis
 *  con los errores de validación y se devuelve como resultado; cualquier otro error (sin token, sin
 *  perfil) lanza ErrorApi con el mensaje del servidor. */
export async function enviarXlsx<T>(perfil: Perfil, ruta: string, contenido: ArrayBuffer): Promise<T> {
  const r = await fetch(url(ruta), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      'X-Perfil': perfil,
      ...cabecerasToken(),
    },
    body: contenido,
  });
  if (r.status === 422) {
    const cuerpo = await r.clone().json().catch(() => null);
    if (cuerpo && typeof cuerpo === 'object' && 'valido' in cuerpo) return cuerpo as T;
  }
  return leer<T>(r);
}
