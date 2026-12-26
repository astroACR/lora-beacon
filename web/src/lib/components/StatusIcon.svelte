<script lang="ts">
  // Ícono por forma, nunca solo por color (U2): círculo (OK), triángulo (inmóvil), rombo (apagado por calor, D126),
  // círculo punteado (sin reporte), anillo ámbar (batería baja), punto rojo con halo (mayday),
  // círculo rojo punteado (cancelado por bombero) y "?" (nodo no identificado, A25).
  import type { EstadoBombero } from '../api/tipos';

  interface Props {
    estado: EstadoBombero | 'no_identificado';
  }
  let { estado }: Props = $props();

  const TITULO: Record<Props['estado'], string> = {
    ok: 'OK',
    sin_reporte: 'Sin reporte',
    inmovil: 'Inmóvil',
    apagado_termico: 'Equipo apagado por calor — controlar por radio',
    bateria_baja: 'Batería baja',
    mayday: 'Mayday',
    cancelado_bombero: 'Cancelado por bombero',
    no_identificado: 'No identificado',
    sin_equipo: 'Sin equipo RF',
  };
</script>

<span class="inline-flex shrink-0 items-center justify-center w-3.5 h-3.5" title={TITULO[estado]} data-icono={estado}>
  {#if estado === 'ok'}
    <span class="block w-3 h-3 rounded-full bg-ok"></span>
  {:else if estado === 'sin_reporte'}
    <span class="block w-3 h-3 rounded-full border-2 border-dashed border-sin-reporte"></span>
  {:else if estado === 'inmovil'}
    <svg class="w-3.5 h-3.5" viewBox="0 0 16 16" aria-hidden="true"><polygon points="8,2 15,14 1,14" fill="var(--color-estado-alerta-relleno)" /></svg>
  {:else if estado === 'apagado_termico'}
    <svg class="w-3.5 h-3.5" viewBox="0 0 16 16" aria-hidden="true">
      <rect x="3" y="3" width="10" height="10" transform="rotate(45 8 8)" fill="var(--color-estado-alerta-relleno)" />
    </svg>
  {:else if estado === 'bateria_baja'}
    <span class="block w-3 h-3 rounded-full border-2 bg-ok border-alerta"></span>
  {:else if estado === 'mayday'}
    <!-- Punto fijo con un halo que late (1 destello/s, bajo el máximo de 3, SW-UI-09). -->
    <span class="relative block w-3.5 h-3.5">
      <span class="absolute inset-0 rounded-full bg-mayday animate-ping"></span>
      <span class="absolute inset-0 rounded-full bg-mayday"></span>
    </span>
  {:else if estado === 'cancelado_bombero'}
    <span class="block w-3.5 h-3.5 rounded-full border-2 border-dashed border-mayday"></span>
  {:else if estado === 'sin_equipo'}
    <span class="block w-3 h-3 rounded-full border-[1.5px] border-fuerte/70 bg-superficie-alt"></span>
  {:else}
    <span class="flex w-3.5 h-3.5 items-center justify-center rounded-[3px] border-[1.5px] border-fuerte text-[10px] font-bold leading-none text-primario">?</span>
  {/if}
</span>
