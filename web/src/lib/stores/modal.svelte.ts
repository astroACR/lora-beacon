// Modal activo de la interfaz (a lo más uno). Se dibuja en App.svelte para que funcione en todas las
// pantallas: el cierre de un mayday sin incidente (D48) también se ofrece en el enlace previo.

export type Modal =
  | { tipo: 'cerrar_mayday'; alarma_id: number } // D31, SIS-CON-11
  | { tipo: 'cuadrilla'; destino: number | 'nueva'; preseleccion: number[] } // SW-ASG-01 a 04 (A10)
  | { tipo: 'nodo_tardio'; dispositivo_id: string } // SW-ASG-05 (A11)
  | { tipo: 'quitar'; dispositivo_id: string } // D63, D68
  | { tipo: 'cambiar_equipo'; dispositivo_id: string } // D63
  | { tipo: 'identificar'; node_id: number } // D77, SW-ASG-06
  | { tipo: 'disolver'; cuadrilla_id: number }; // D59

export const modal = $state<{ actual: Modal | null }>({ actual: null });

export function abrirModal(m: Modal): void {
  modal.actual = m;
}

export function cerrarModal(): void {
  modal.actual = null;
}
