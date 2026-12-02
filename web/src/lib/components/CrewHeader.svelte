<script lang="ts">
  // Encabezado de cuadrilla de 32 px (U2): cuadrilla y tarea en texto libre, "Rotar" cuando su
  // despliegue supera T_zona (lo decide el servidor, D56) y el tiempo desplegado de la cuadrilla.
  // Tocarlo abre la tarjeta de la cuadrilla en la columna del mapa, con sus acciones de 44 px
  // (Desplegar/Replegar, Editar, Subir/Bajar, Disolver; A9, A28; decisión del autor en P5): el
  // encabezado conserva su alto (D78).
  import type { Cuadrilla } from '../api/tipos';
  import { duracion } from '../formato';
  import { segundosDesde } from '../stores/servidor.svelte';

  interface Props {
    cuadrilla: Cuadrilla | null; // null: "Sin asignar · en PM"
    enfocado?: boolean;
    onenfocar?: () => void;
  }
  let { cuadrilla: c, enfocado = false, onenfocar }: Props = $props();

  const rotar = $derived(c?.alerta_t_zona ?? false);
  const titulo = $derived(c === null ? 'Sin asignar · en PM' : c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre);
  const tiempo = $derived(c === null ? '—' : c.desplegada_desde === null ? 'Replegada' : duracion(segundosDesde(c.desplegada_desde)));
</script>

{#snippet contenido()}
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
{/snippet}

{#if c === null}
  <div class="w-full h-[32px] px-3 flex items-center justify-between gap-2 border-y border-suave bg-superficie-alt" data-testid="encabezado-cuadrilla" data-rotar={false}>
    {@render contenido()}
  </div>
{:else}
  <button
    type="button"
    class="w-full h-[32px] px-3 flex items-center justify-between gap-2 border-y border-suave text-left cursor-pointer {rotar
      ? 'bg-alerta-fondo'
      : 'bg-superficie-alt'} {enfocado ? 'ring-2 ring-inset ring-accion' : ''}"
    onclick={onenfocar}
    data-testid="encabezado-cuadrilla"
    data-rotar={rotar}
    data-cuadrilla={c.id}
    aria-label="Cuadrilla {titulo}: acciones"
  >
    {@render contenido()}
  </button>
{/if}
