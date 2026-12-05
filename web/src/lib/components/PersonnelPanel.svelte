<script lang="ts">
  // Columna derecha de 480 px (Diseño 3): lista de personal con switch [ Por Compañía | Por Cuadrilla ].
  // Por defecto agrupa por Compañía CBP Peñaflor (1ª–6ª con color oficial en encabezado), mostrando
  // todos los beacons activos (caracterizados y sin caracterizar).
  import type { Bombero, Compania } from '../api/tipos';
  import { servidor } from '../stores/servidor.svelte';
  import { bomberos, grupos } from '../vista';
  import CrewHeader from './CrewHeader.svelte';
  import FirefighterRow from './FirefighterRow.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    antiguos: boolean;
  }
  let { enfocado, onenfocar, antiguos }: Props = $props();

  let modo = $state<'compania' | 'cuadrilla'>('compania');

  const listaCuadrillas = $derived(grupos(servidor.entidades));
  const todosBomberos = $derived(bomberos(servidor.entidades));

  const gruposCompania = $derived.by(() => {
    const mapa = new Map<number | string, { compania: Compania | null; filas: Bombero[] }>();
    for (const c of servidor.companias) {
      mapa.set(c.id, { compania: c, filas: [] });
    }
    for (const b of todosBomberos) {
      const k = b.compania_id ?? 'otra';
      let g = mapa.get(k);
      if (!g) {
        g = { compania: null, filas: [] };
        mapa.set(k, g);
      }
      g.filas.push(b);
    }
    const resultado = [...mapa.values()].filter((g) => g.filas.length > 0);
    for (const g of resultado) {
      // Oficiales con voz de mando primero (orden_mando), luego caracterizados, luego sin caracterizar.
      g.filas.sort((a, b) => {
        if (a.orden_mando !== b.orden_mando) return a.orden_mando - b.orden_mando;
        if (a.caracterizado !== b.caracterizado) return a.caracterizado ? -1 : 1;
        return (a.dispositivo_id ?? a.nombre).localeCompare(b.dispositivo_id ?? b.nombre, 'es', { numeric: true });
      });
    }
    return resultado;
  });
</script>

<aside class="relative w-full lg:w-[480px] shrink-0 bg-superficie border-l border-suave flex flex-col overflow-hidden">
  <!-- Switch superior [ Por Compañía | Por Cuadrilla ] -->
  <div class="px-3 py-2 border-b border-suave bg-superficie-alt/60 flex items-center justify-between gap-2 shrink-0">
    <div class="inline-flex rounded-lg border border-suave bg-superficie p-0.5" role="tablist" aria-label="Agrupación de personal" data-testid="switch-agrupacion">
      <button
        type="button"
        role="tab"
        aria-selected={modo === 'compania'}
        class="px-3 py-1 rounded-md text-xs font-bold cursor-pointer transition-colors {modo === 'compania'
          ? 'bg-accion text-sobre-primaria'
          : 'text-secundario hover:text-primario'}"
        onclick={() => (modo = 'compania')}
        data-testid="tab-por-compania"
      >
        Por Compañía
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={modo === 'cuadrilla'}
        class="px-3 py-1 rounded-md text-xs font-bold cursor-pointer transition-colors {modo === 'cuadrilla'
          ? 'bg-accion text-sobre-primaria'
          : 'text-secundario hover:text-primario'}"
        onclick={() => (modo = 'cuadrilla')}
        data-testid="tab-por-cuadrilla"
      >
        Por Cuadrilla
      </button>
    </div>
    <span class="text-[11px] font-semibold text-secundario tabular-nums">
      {todosBomberos.length} activos
    </span>
  </div>

  <div class="overflow-y-auto flex-1" data-testid="lista-personal">
    {#if modo === 'compania'}
      {#each gruposCompania as g (g.compania?.id ?? 'otra')}
        {@const sinCar = g.filas.filter((x) => !x.caracterizado).length}
        <div class="mb-0.5" data-testid="grupo-compania" data-compania-id={g.compania?.id ?? 'otra'}>
          <div
            class="h-[32px] px-3 flex items-center justify-between gap-2 text-xs font-bold text-white"
            style="background-color: {g.compania?.color_hex ?? '#4B5563'}"
          >
            <span class="truncate">{g.compania?.nombre ?? 'Sin compañía asignada'}</span>
            <span class="flex items-center gap-2 shrink-0 text-[11px] opacity-95">
              {#if sinCar > 0}
                <span class="px-1.5 py-0.5 rounded bg-black/25">{sinCar} sin caract.</span>
              {/if}
              <span>{g.filas.length}</span>
            </span>
          </div>
          {#each g.filas as b (b.bombero_id)}
            <FirefighterRow
              bombero={b}
              enfocado={enfocado === `bombero:${b.bombero_id}`}
              onenfocar={() => onenfocar(`bombero:${b.bombero_id}`)}
            />
          {/each}
        </div>
      {:else}
        <p class="p-4 text-sm text-secundario">Sin beacons activos en el incidente.</p>
      {/each}
    {:else}
      {#each listaCuadrillas as g (g.cuadrilla?.id ?? 'pm')}
        <div class="mb-0.5" data-testid="grupo-cuadrilla">
          <CrewHeader
            cuadrilla={g.cuadrilla}
            enfocado={g.cuadrilla !== null && enfocado === `cuadrilla:${g.cuadrilla.id}`}
            onenfocar={g.cuadrilla ? () => onenfocar(`cuadrilla:${g.cuadrilla!.id}`) : undefined}
          />
          {#each g.filas as b (b.bombero_id)}
            <FirefighterRow
              bombero={b}
              mostrarCompania
              enfocado={enfocado === `bombero:${b.bombero_id}`}
              onenfocar={() => onenfocar(`bombero:${b.bombero_id}`)}
            />
          {/each}
        </div>
      {:else}
        <p class="p-4 text-sm text-secundario">Sin beacons activos en el incidente.</p>
      {/each}
    {/if}
  </div>

  {#if antiguos}
    <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
  {/if}
</aside>
