// Modal activo de la interfaz (a lo más uno). Se dibuja en App.svelte para que funcione en todas las
// pantallas: el cierre de un mayday sin incidente (D48) también se ofrece en el enlace previo.

export type Modal =
  | { tipo: 'cerrar_mayday'; alarma_id: number } // D31, SIS-CON-11
  | { tipo: 'cuadrilla'; destino: number | 'nueva'; preseleccion: number[] } // SW-ASG-01 a 04 (A10)
  | { tipo: 'nodo_tardio'; dispositivo_id: string } // SW-ASG-05 (A11)
  | { tipo: 'quitar'; dispositivo_id: string } // D63, D68
  | { tipo: 'cambiar_equipo'; dispositivo_id: string } // D63
  | { tipo: 'identificar'; node_id: number } // D77, SW-ASG-06
  | { tipo: 'disolver'; cuadrilla_id: number } // D59
  | { tipo: 'clima' } // A15, SW-UI-11
  | { tipo: 'pm'; lat?: number; lon?: number } // D76, D86, Q11
  | { tipo: 'infra_pos'; dispositivo_id: string; lat?: number; lon?: number } // D46, A17
  | { tipo: 'cerrar_incidente' } // D49, D59
  | { tipo: 'mover_bombero'; bombero_id: number } // D89
  | { tipo: 'confirmar_movimiento'; bombero_id: number; destino_cuadrilla_id: number | null } // D89
  | { tipo: 'configurar_cuerpo' }; // D92: onboarding e importación .xlsx de Cuerpo de Bomberos

export type DestinoMapa = { tipo: 'pm' } | { tipo: 'infra_pos'; dispositivo_id: string };

export const modal = $state<{ actual: Modal | null }>({ actual: null });
export const seleccionMapa = $state<{ destino: DestinoMapa | null }>({ destino: null });

export function abrirModal(m: Modal): void {
  seleccionMapa.destino = null;
  modal.actual = m;
}

export function cerrarModal(): void {
  modal.actual = null;
}

export function pedirPuntoEnMapa(destino: DestinoMapa): void {
  modal.actual = null;
  seleccionMapa.destino = destino;
}

export function cancelarSeleccionMapa(): void {
  const d = seleccionMapa.destino;
  seleccionMapa.destino = null;
  if (d) modal.actual = d;
}

export function completarSeleccionMapa(lat: number, lon: number): void {
  const d = seleccionMapa.destino;
  seleccionMapa.destino = null;
  if (!d) return;
  if (d.tipo === 'pm') modal.actual = { tipo: 'pm', lat, lon };
  else modal.actual = { tipo: 'infra_pos', dispositivo_id: d.dispositivo_id, lat, lon };
}
