// Ayudante compartido para mover o asignar bomberos en Panel 2 (drag & drop y alternativa táctil, D89).
// Respeta el registro de despliegues (D56, D58, D59): desde "Sin asignar" o cuadrillas replegadas
// el cambio es directo; desde una cuadrilla desplegada o si el bombero es su líder exige
// confirmación rápida antes de ejecutar PATCH /api/cuadrillas/{id}.

import { operar, textoError } from './acciones';
import type { Bombero, Cuadrilla } from './api/tipos';
import { abrirModal, cerrarModal } from './stores/modal.svelte';
import { servidor } from './stores/servidor.svelte';
import { avisar } from './stores/toasts.svelte';
import { bomberos, cuadrillas } from './vista';

export interface ContextoConfirmacion {
  bombero: Bombero;
  origen: Cuadrilla;
  destino: Cuadrilla | null;
  esDesplegada: boolean;
  esLider: boolean;
}

export function buscarBombero(bomberoId: number): Bombero | null {
  return bomberos(servidor.entidades).find((b) => b.bombero_id === bomberoId) ?? null;
}

export function buscarCuadrilla(cuadrillaId: number | null): Cuadrilla | null {
  if (cuadrillaId === null) return null;
  return cuadrillas(servidor.entidades).find((c) => c.id === cuadrillaId) ?? null;
}

export function contextoConfirmacion(bomberoId: number, destinoCuadrillaId: number | null): ContextoConfirmacion | null {
  const b = buscarBombero(bomberoId);
  if (!b || b.cuadrilla_id === null || b.cuadrilla_id === destinoCuadrillaId) return null;
  const origen = buscarCuadrilla(b.cuadrilla_id);
  if (!origen) return null;
  const esDesplegada = origen.desplegada_desde !== null;
  const esLider = origen.lider_bombero_id === b.bombero_id;
  if (!esDesplegada && !esLider) return null;
  return {
    bombero: b,
    origen,
    destino: buscarCuadrilla(destinoCuadrillaId),
    esDesplegada,
    esLider,
  };
}

export async function ejecutarMovimientoDirecto(bomberoId: number, destinoCuadrillaId: number | null): Promise<boolean> {
  const b = buscarBombero(bomberoId);
  if (!b || b.cuadrilla_id === destinoCuadrillaId) return false;
  const origen = buscarCuadrilla(b.cuadrilla_id);
  const destino = buscarCuadrilla(destinoCuadrillaId);

  try {
    if (destinoCuadrillaId !== null) {
      await operar('PATCH', `/api/cuadrillas/${destinoCuadrillaId}`, { agregar: [bomberoId] });
      avisar(`${b.nombre} (${b.dispositivo_id}) asignado a ${destino?.nombre ?? 'la cuadrilla'}.`, origen?.desplegada_desde ? 'warn' : 'ok');
    } else if (b.cuadrilla_id !== null) {
      await operar('PATCH', `/api/cuadrillas/${b.cuadrilla_id}`, { retirar: [bomberoId] });
      avisar(`${b.nombre} (${b.dispositivo_id}) devuelto a Sin asignar · en PM.`, origen?.desplegada_desde ? 'warn' : 'ok');
    }
    return true;
  } catch (e) {
    avisar(textoError(e), 'danger');
    return false;
  }
}

export async function solicitarMovimientoBombero(bomberoId: number, destinoCuadrillaId: number | null): Promise<void> {
  const b = buscarBombero(bomberoId);
  if (!b || b.cuadrilla_id === destinoCuadrillaId) {
    cerrarModal();
    return;
  }
  const conf = contextoConfirmacion(bomberoId, destinoCuadrillaId);
  if (conf) {
    abrirModal({ tipo: 'confirmar_movimiento', bombero_id: bomberoId, destino_cuadrilla_id: destinoCuadrillaId });
    return;
  }
  const ok = await ejecutarMovimientoDirecto(bomberoId, destinoCuadrillaId);
  if (ok) cerrarModal();
}
