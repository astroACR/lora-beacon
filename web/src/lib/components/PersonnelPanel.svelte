<script lang="ts">
  // Columna derecha de 480 px (Diseño 3): lista de personal con switch [ Por Compañía | Por Cuadrilla ].
  // Por defecto agrupa por Compañía CBP Peñaflor (1ª–6ª con color oficial en encabezado), mostrando
  // todos los beacons activos (caracterizados y sin caracterizar).
  import type { Bombero, Compania } from '../api/tipos';
  import { chipSobreHex, textoSobreHex } from '../formato';
  import { servidor } from '../stores/servidor.svelte';
  import { bomberos, grupos } from '../vista';
  import CrewHeader from './CrewHeader.svelte';
  import FirefighterRow from './FirefighterRow.svelte';

  interface Props {
    agrupacion: 'compania' | 'cuadrilla';
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    antiguos: boolean;
    esVertical?: boolean;
  }
  let {
    agrupacion,
    enfocado,
    onenfocar,
    antiguos,
    esVertical = false,
  }: Props = $props();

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
  class="relative flex min-h-0 flex-1 flex-col overflow-hidden bg-superficie"
  data-testid="panel-personal-operativo"
>
  <div class="flex shrink-0 items-center justify-between gap-2 border-b border-suave bg-superficie-alt/60 px-3 py-2">
    <h2 class="truncate text-xs font-bold uppercase tracking-wide text-primario">
      {agrupacion === 'compania' ? 'Por compañía' : 'Por cuadrilla'}
    </h2>
    <span class="shrink-0 text-[11px] font-semibold tabular-nums text-secundario">{todosBomberos.length} activos</span>
  </div>

  <div
    class="min-h-0 flex-1 overflow-y-auto"
    data-testid={agrupacion === 'compania' ? 'lista-companias' : 'lista-cuadrillas-mapa'}
  >
    {#if agrupacion === 'compania'}
      {#each gruposCompania as g (g.esComandancia ? 'comandancia' : (g.compania?.id ?? 'otra'))}
        {@const sinCar = g.filas.filter((x) => !x.caracterizado).length}
        {@const bgCia = g.esComandancia
          ? (servidor.cuerpo?.color_institucional ?? '#A3192E')
          : (g.compania?.color_hex ?? '#404040')}
        {@const tituloCia = g.esComandancia
          ? (servidor.cuerpo ? `Comandancia · ${servidor.cuerpo.sigla}` : 'Comandancia')
          : (g.compania?.nombre ?? 'Sin compañía asignada')}
        <div
          class="overflow-hidden border-b border-suave"
          data-testid="grupo-compania"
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
              mostrarCompania
              enfocado={enfocado === `bombero:${b.bombero_id}`}
              onenfocar={() => onenfocar(`bombero:${b.bombero_id}`)}
            />
          {/each}
        </div>
      {:else}
        <p class="p-4 text-sm text-secundario">Sin personal con compañía asignada.</p>
      {/each}
    {:else}
      {#each listaCuadrillas as g (g.cuadrilla?.id ?? 'pm')}
        <div
          class="overflow-hidden border-b border-suave"
          data-testid="grupo-cuadrilla"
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
        <p class="p-4 text-sm text-secundario">Sin cuadrillas disponibles.</p>
      {/each}
    {/if}
  </div>

  {#if antiguos}
    <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
  {/if}
</aside>
