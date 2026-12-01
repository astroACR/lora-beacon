// Mensajes flotantes no invasivos (la maqueta los usa en lugar de alert()).

export type Tono = 'info' | 'ok' | 'warn' | 'danger';

export interface Toast {
  id: number;
  texto: string;
  tono: Tono;
}

// Duración en pantalla, como en la maqueta (3,6 s).
const DURACION_MS = 3600;

export const toasts = $state<Toast[]>([]);
let siguiente = 1;

export function avisar(texto: string, tono: Tono = 'info'): void {
  const id = siguiente++;
  toasts.push({ id, texto, tono });
  setTimeout(() => {
    const i = toasts.findIndex((t) => t.id === id);
    if (i >= 0) toasts.splice(i, 1);
  }, DURACION_MS);
}
