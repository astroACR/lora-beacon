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

export async function obtener<T>(ruta: string): Promise<T> {
  return leer<T>(await fetch(url(ruta), { cache: 'no-store' }));
}

export async function accion<T>(perfil: Perfil, metodo: 'POST' | 'PATCH' | 'PUT', ruta: string, cuerpo?: unknown): Promise<T> {
  const r = await fetch(url(ruta), {
    method: metodo,
    headers: { 'Content-Type': 'application/json', 'X-Perfil': perfil },
    body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
  });
  return leer<T>(r);
}
