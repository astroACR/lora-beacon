// Acciones de los operadores (P5). Cada una va al servidor con el perfil en X-Perfil y queda en la
// bitácora con hora y perfil (SIS-CON-09, SW-ASG-04). La interfaz no cambia nada por su cuenta: el
// resultado llega por el SSE como un cambio de las entidades (SW-CON-03).

import { accion, ErrorApi } from './api/cliente';
import { sesion } from './stores/sesion.svelte';

export { ErrorApi };

type Metodo = 'POST' | 'PATCH' | 'PUT';

export async function operar<T = Record<string, unknown>>(metodo: Metodo, ruta: string, cuerpo?: unknown): Promise<T> {
  if (!sesion.perfil) throw new ErrorApi(400, 'sin_perfil', 'Elige un perfil antes de operar.');
  return accion<T>(sesion.perfil, metodo, ruta, cuerpo);
}

/** Texto para el operador de un error de la API. Los mensajes del servidor ya vienen en español. */
export function textoError(e: unknown): string {
  if (!(e instanceof ErrorApi)) return 'No se pudo contactar al servidor local.';
  switch (e.codigo) {
    case 'sin_incidente':
      return 'No hay un incidente abierto.';
    case 'mayday_abierto':
      return 'Ese equipo tiene un mayday sin cerrar: ciérralo con "Emergencia superada" antes (D63, D68).';
    case 'alarma_cerrada':
      return 'Ese mayday ya fue cerrado por otro operador.';
    default:
      return e.message;
  }
}
