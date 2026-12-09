<script lang="ts">
  // Columna derecha de 480 px (Diseño 3): lista de personal con switch [ Por Compañía | Por Cuadrilla ].
  // Por defecto agrupa por Compañía CBP Peñaflor (1ª–6ª con color oficial en encabezado), mostrando
  // todos los beacons activos (caracterizados y sin caracterizar).
  import type { Bombero, Compania } from '../api/tipos';
  import { chipSobreHex, textoSobreHex } from '../formato';
  import type { PresetLayout } from '../stores/layout.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { bomberos, grupos } from '../vista';
  import CrewHeader from './CrewHeader.svelte';
  import FirefighterRow from './FirefighterRow.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    antiguos: boolean;
    anchoPx?: number;
    esVertical?: boolean;
    preset?: PresetLayout | 'custom';
    onpreset?: (p: PresetLayout) => void;
  }
  let {
    enfocado,
    onenfocar,
    antiguos,
    anchoPx = 480,
    esVertical = false,
    preset = 'default',
    onpreset,
  }: Props = $props();

  let modo = $state<'compania' | 'cuadrilla'>('compania');

  const listaCuadrillas = $derived(grupos(servidor.entidades));
  const todosBomberos = $derived(bomberos(servidor.entidades));

  const gruposCompania = $derived.by(() => {
    const comandancia: Bombero[] = [];
    const mapa = new Map<number | string, { compania: Compania | null; esComandancia?: boolean; filas: Bombero[] }>();
    for (const c of servidor.companias) {
      mapa.set(c.id, { compania: c, filas: [] });
    }
    for (const b of todosBomberos) {
      if (esVertical && b.ambito_mando === 'comandancia') {
        comandancia.push(b);
        continue;
      }
      const k = b.compania_id ?? 'otra';
      let g = mapa.get(k);
      if (!g) {
        g = { compania: null, filas: [] };
        mapa.set(k, g);
      }
      g.filas.push(b);
    }
    const ordenar = (arr: Bombero[]) =>
      arr.sort((a, b) => {
        if (a.orden_mando !== b.orden_mando) return a.orden_mando - b.orden_mando;
        if (a.caracterizado !== b.caracterizado) return a.caracterizado ? -1 : 1;
        return (a.dispositivo_id ?? a.nombre).localeCompare(b.dispositivo_id ?? b.nombre, 'es', { numeric: true });
      });
    const resultado: { compania: Compania | null; esComandancia?: boolean; filas: Bombero[] }[] = [];
    if (comandancia.length > 0) {
      resultado.push({ compania: null, esComandancia: true, filas: ordenar(comandancia) });
    }
    for (const g of mapa.values()) {
      if (g.filas.length > 0) {
        ordenar(g.filas);
        resultado.push(g);
      }
    }
    return resultado;
  });
</script>

<aside
  class="relative shrink-0 bg-superficie flex flex-col overflow-hidden {esVertical
    ? 'w-full flex-1 min-h-0 border-t border-suave'
    : 'border-l border-suave'}"
  style={esVertical ? undefined : `width: ${anchoPx}px`}
  data-testid="panel-personal-operativo"
>
  <!-- Switch superior [ Por Compañía | Por Cuadrilla ] + Presets de proporción (D96) -->
  <div class="px-3 py-2 border-b border-suave bg-superficie-alt/60 flex items-center justify-between gap-2 shrink-0">
    <div class="inline-flex rounded-lg border border-suave bg-superficie p-0.5" role="tablist" aria-label="Agrupación de personal" data-testid="switch-agrupacion">
      <button
        type="button"
        role="tab"
        aria-selected={modo === 'compania'}
        class="px-3 py-1 rounded-md text-xs font-bold cursor-pointer transition-colors {modo === 'compania'
          ? 'bg-accion text-sobre-accion'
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
          ? 'bg-accion text-sobre-accion'
          : 'text-secundario hover:text-primario'}"
        onclick={() => (modo = 'cuadrilla')}
        data-testid="tab-por-cuadrilla"
      >
        Por Cuadrilla
      </button>
    </div>
    <div class="flex items-center gap-1.5 shrink-0">
      {#if onpreset}
        <div class="inline-flex rounded-md border border-suave bg-superficie p-0.5 text-[10px] font-bold" role="group" aria-label="Disposición de paneles" data-testid="presets-layout">
          <button
            type="button"
            class="px-1.5 py-0.5 rounded cursor-pointer {preset === 'default' ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
            onclick={() => onpreset('default')}
            title="Proporción estándar"
            data-testid="preset-default"
          >
            Est.
          </button>
          <button
            type="button"
            class="px-1.5 py-0.5 rounded cursor-pointer {preset === 'mapa' ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
            onclick={() => onpreset('mapa')}
            title="Priorizar mapa"
            data-testid="preset-mapa"
          >
            Mapa+
          </button>
          <button
            type="button"
            class="px-1.5 py-0.5 rounded cursor-pointer {preset === 'personal' ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
            onclick={() => onpreset('personal')}
            title="Priorizar lista de personal"
            data-testid="preset-personal"
          >
            Lista+
          </button>
        </div>
      {/if}
      <span class="text-[11px] font-semibold text-secundario tabular-nums">
        {todosBomberos.length} activos
      </span>
    </div>
  </div>

  <div
    class="overflow-y-auto flex-1 {esVertical ? 'grid grid-cols-1 sm:grid-cols-2 gap-2.5 p-2.5 content-start' : ''}"
    data-testid="lista-personal"
  >
    {#if modo === 'compania'}
      {#each gruposCompania as g (g.esComandancia ? 'comandancia' : (g.compania?.id ?? 'otra'))}
        {@const sinCar = g.filas.filter((x) => !x.caracterizado).length}
        {@const bgCia = g.esComandancia
          ? (servidor.cuerpo?.color_institucional ?? '#A3192E')
          : (g.compania?.color_hex ?? '#404040')}
        {@const tituloCia = g.esComandancia
          ? (servidor.cuerpo ? `Comandancia · ${servidor.cuerpo.sigla}` : 'Comandancia')
          : (g.compania?.nombre ?? 'Sin compañía asignada')}
        <div
          class={esVertical
            ? 'rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs self-start'
            : 'mb-0.5'}
          data-testid={esVertical ? 'tarjeta-grupo-vertical' : 'grupo-compania'}
          data-compania-id={g.esComandancia ? 'comandancia' : (g.compania?.id ?? 'otra')}
        >
          <div
            class="h-[32px] px-3 flex items-center justify-between gap-2 text-xs font-bold border-b border-suave/70"
            style="background-color: {bgCia}; color: {textoSobreHex(bgCia)}"
          >
            <span class="truncate">{tituloCia}</span>
            <span class="flex items-center gap-2 shrink-0 text-[11px] opacity-95">
              {#if sinCar > 0}
                <span class="px-1.5 py-0.5 rounded" style="background-color: {chipSobreHex(bgCia)}">{sinCar} sin caract.</span>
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
        <p class="p-4 text-sm text-secundario {esVertical ? 'col-span-full' : ''}">Sin beacons activos en el incidente.</p>
      {/each}
    {:else}
      {#each listaCuadrillas as g (g.cuadrilla?.id ?? 'pm')}
        <div
          class={esVertical
            ? 'rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs self-start'
            : 'mb-0.5'}
          data-testid={esVertical ? 'tarjeta-grupo-vertical' : 'grupo-cuadrilla'}
        >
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
        <p class="p-4 text-sm text-secundario {esVertical ? 'col-span-full' : ''}">Sin beacons activos en el incidente.</p>
      {/each}
    {/if}
  </div>

  {#if antiguos}
    <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
  {/if}
</aside>
