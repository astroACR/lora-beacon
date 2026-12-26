// Selecciones de las entidades para cada pantalla. Solo ordenan, agrupan y cuentan lo que calculó
// el servidor; ningún estado se deriva aquí (SW-CON-03).

import type {
  Alarma,
  Bombero,
  Clima,
  Cuadrilla,
  Entidad,
  EstadoAlarma,
  EstadoBombero,
  Incidente,
  MaydayDanado,
  Nodo,
  Pm,
  Salud,
} from './api/tipos';
import { horaServidor } from './formato';

type Entidades = Record<string, Entidad>;

function deTipo<T extends Entidad>(e: Entidades, tipo: T['tipo']): T[] {
  return Object.values(e).filter((x): x is T => x.tipo === tipo);
}

export function incidente(e: Entidades): Incidente | null {
  return (e['incidente'] as Incidente | undefined) ?? null;
}

export function salud(e: Entidades): Salud | null {
  return (e['salud'] as Salud | undefined) ?? null;
}

export function climaActual(e: Entidades): Clima | null {
  return (e['clima'] as Clima | undefined) ?? null;
}

export function pmActual(e: Entidades): Pm | null {
  return (e['pm'] as Pm | undefined) ?? null;
}

export function bomberos(e: Entidades): Bombero[] {
  return deTipo<Bombero>(e, 'bombero').sort((a, b) => a.orden - b.orden);
}

export function cuadrillas(e: Entidades): Cuadrilla[] {
  return deTipo<Cuadrilla>(e, 'cuadrilla').sort((a, b) => a.orden - b.orden);
}

export function maydaysDanados(e: Entidades): MaydayDanado[] {
  return deTipo<MaydayDanado>(e, 'mayday_danado').sort((a, b) => a.ts.localeCompare(b.ts));
}

export function nodos(e: Entidades, tipo: Nodo['tipo']): Nodo[] {
  return deTipo<Nodo>(e, tipo);
}

export function gateway(e: Entidades): Nodo | null {
  return nodos(e, 'infra').find((n) => n.tipo_dispositivo === 'gateway') ?? null;
}

export interface Grupo {
  cuadrilla: Cuadrilla | null; // null: "Sin asignar · en PM"
  filas: Bombero[];
}

/** Lista de personal (SW-UI-06): cuadrillas en el orden del CI (D57), líder primero, y al final
 *  los bomberos sin cuadrilla. El orden de las filas lo da el servidor (`orden`). */
export function grupos(e: Entidades): Grupo[] {
  const lista = bomberos(e);
  const r: Grupo[] = cuadrillas(e).map((c) => ({ cuadrilla: c, filas: lista.filter((b) => b.cuadrilla_id === c.id) }));
  const sueltos = lista.filter((b) => b.cuadrilla_id === null);
  if (sueltos.length) r.push({ cuadrilla: null, filas: sueltos });
  return r;
}

const GRUPO_ALARMA: Record<EstadoAlarma, number> = { activa: 0, reconocida: 1, cancelada: 2 };

/** D44 y D65: primero las activas sin reconocer, luego las reconocidas y al final las canceladas
 *  por el bombero; dentro de cada grupo, la más antigua arriba. */
export function alarmasOrdenadas(e: Entidades): Alarma[] {
  return deTipo<Alarma>(e, 'alarma').sort(
    (a, b) =>
      GRUPO_ALARMA[a.estado] - GRUPO_ALARMA[b.estado] || Date.parse(a.ts_inicio) - Date.parse(b.ts_inicio) || a.id - b.id,
  );
}

// D75: el mayday, también el cancelado por el bombero mientras no se cierra (D31), suma a "en alerta".
const EN_ALERTA: EstadoBombero[] = ['mayday', 'cancelado_bombero', 'sin_reporte', 'inmovil', 'apagado_termico', 'bateria_baja'];

/** Contadores de la barra (D66, D75, D93, A29). Solo informan: no filtran la lista (D75).
 *  Separa estrictamente telemetría RF (`ok` / `alerta` / `mayday` solo cuentan beacons reales) de
 *  la contabilidad de personal (`sinEquipo` y `dotacionTotal`). */
export function contadores(e: Entidades): {
  ok: number;
  alerta: number;
  mayday: number;
  sinEquipo: number;
  dotacionTotal: number;
} {
  const lista = bomberos(e);
  const cuads = cuadrillas(e);
  const sinNominarTotal = cuads.reduce((acc, c) => acc + (c.sin_nominar ?? 0), 0);
  const nominalesSinEquipo = lista.filter((b) => b.dispositivo_id === null || b.estado === 'sin_equipo').length;
  const conEquipo = lista.filter((b) => b.dispositivo_id !== null && b.estado !== 'sin_equipo');
  return {
    ok: conEquipo.filter((b) => b.estado === 'ok').length,
    alerta: conEquipo.filter((b) => EN_ALERTA.includes(b.estado)).length,
    mayday: deTipo<Alarma>(e, 'alarma').length,
    sinEquipo: nominalesSinEquipo + sinNominarTotal,
    dotacionTotal: lista.length + sinNominarTotal,
  };
}

/** Título unificado para banners y filas de cola de mayday (D47, D63, SIS-CON-02). */
export function tituloAlarma(a: Alarma, listaBomberos: Bombero[], listaCuadrillas: Cuadrilla[]): string {
  if (a.nombre) {
    const b = a.bombero_id === null ? null : (listaBomberos.find((x) => x.bombero_id === a.bombero_id) ?? null);
    const cu = b?.cuadrilla_id == null ? null : (listaCuadrillas.find((x) => x.id === b.cuadrilla_id) ?? null);
    const c = cu ? (cu.tarea ? `${cu.nombre} · ${cu.tarea}` : cu.nombre) : (a.cuadrilla ?? 'Sin cuadrilla');
    return `${a.nombre} · ${c}`;
  }
  if (a.dispositivo_id === null) return `Equipo no identificado · ${a.node_id_texto}`;
  if (a.ultimo_usuario) return `${a.dispositivo_id} · último usuario: ${a.ultimo_usuario} (desenlazado ${horaServidor(a.desenlazado)})`;
  return `${a.dispositivo_id} · sin bombero enlazado`;
}
