<script lang="ts">
  // Encabezado de cuadrilla de 32 px (U2): cuadrilla y tarea en texto libre, "Rotar" cuando su
  // despliegue supera T_zona (lo decide el servidor, D56) y el tiempo desplegado de la cuadrilla.
  // Las acciones Desplegar, Replegar y reordenar llegan en P5 (A9, A28).
  import type { Cuadrilla } from '../api/tipos';
  import { duracion } from '../formato';
  import { segundosDesde } from '../stores/servidor.svelte';

  interface Props {
    cuadrilla: Cuadrilla | null; // null: "Sin asignar · en PM"
  }
  let { cuadrilla: c }: Props = $props();

  const rotar = $derived(c?.alerta_t_zona ?? false);
  const titulo = $derived(c === null ? 'Sin asignar · en PM' : c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre);
  const tiempo = $derived(c === null ? '—' : c.desplegada_desde === null ? 'Replegada' : duracion(segundosDesde(c.desplegada_desde)));
</script>

<div
  class="h-[32px] px-3 flex items-center justify-between gap-2 border-y border-suave {rotar ? 'bg-alerta-fondo' : 'bg-superficie-alt'}"
  data-testid="encabezado-cuadrilla"
  data-rotar={rotar}
>
  <span class="text-[14px] font-semibold truncate {rotar ? 'text-alerta-texto' : 'text-primario'}">{titulo}</span>
  <span class="flex items-center gap-2 shrink-0">
    {#if rotar}
      <span class="px-2 py-0.5 rounded text-[11px] font-bold bg-alerta text-sobre-alerta">Rotar</span>
    {/if}
    <span
      class="text-[13px] tabular-nums {rotar ? 'font-semibold text-alerta-texto' : c?.desplegada_desde ? 'font-semibold text-primario' : 'text-secundario'}"
    >
      {tiempo}
    </span>
  </span>
</div>
