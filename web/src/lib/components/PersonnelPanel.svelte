<script lang="ts">
  // Columna derecha de 480 px: lista de personal agrupada por cuadrilla (SW-UI-06), sin
  // desplazamiento con N_bomberos (SIS-UI-01). Arriba, los equipos sin enlazar (SW-ASG-05) y los
  // nodos no identificados (A25, D47). Lectura: las acciones (enlazar, identificar, armar
  // cuadrilla, seleccionar) llegan en P5.
  import type { Nodo } from '../api/tipos';
  import { edad } from '../formato';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { grupos, nodos } from '../vista';
  import CrewHeader from './CrewHeader.svelte';
  import FirefighterRow from './FirefighterRow.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    antiguos: boolean;
  }
  let { enfocado, onenfocar, antiguos }: Props = $props();

  const lista = $derived(grupos(servidor.entidades));
  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const noIdentificados = $derived(nodos(servidor.entidades, 'no_identificado'));

  function claveNodo(n: Nodo): string {
    return n.tipo === 'no_identificado' ? `no_identificado:${n.node_id}` : `sin_enlazar:${n.dispositivo_id}`;
  }
</script>

<aside class="relative w-full lg:w-[480px] shrink-0 bg-superficie border-l border-suave flex flex-col overflow-hidden">
  <div class="overflow-y-auto flex-1" data-testid="lista-personal">
    {#each sinEnlazar as n (n.dispositivo_id)}
      <div class="mx-2 mt-2 p-2.5 rounded-lg border-2 flex items-center justify-between gap-2 bg-alerta-fondo border-alerta" data-testid="sin-enlazar">
        <div class="text-xs text-alerta-texto">
          <div class="font-bold">Nodo sin enlazar detectado: {n.dispositivo_id}</div>
          <div>Debe enlazarse y salir en cuadrilla nueva (nunca solo).</div>
        </div>
        {#if n.bat_pct !== null && n.estado === 'bateria_baja'}
          <StatusBadge estado="bateria_baja" bat={n.bat_pct} />
        {/if}
      </div>
    {/each}

    {#if noIdentificados.length}
      <section data-testid="no-identificados">
        <div class="h-[32px] px-3 flex items-center justify-between gap-2 border-y border-suave bg-superficie-alt">
          <span class="text-[14px] font-semibold text-primario truncate">No identificados</span>
          <span class="text-[12px] text-secundario">{noIdentificados.length}</span>
        </div>
        {#each noIdentificados as n (n.node_id)}
          {@const clave = claveNodo(n)}
          <button
            type="button"
            class="fila-bombero w-full h-[28px] px-3 flex items-center justify-between gap-2 border-b border-suave/40 text-left cursor-pointer {n.estado ===
            'mayday'
              ? 'bg-mayday-fondo'
              : ''} {enfocado === clave ? 'ring-2 ring-inset ring-accion' : ''}"
            onclick={() => onenfocar(clave)}
            data-testid="fila-no-identificado"
          >
            <span class="flex items-center gap-2 min-w-0">
              <StatusIcon estado="no_identificado" />
              <span class="text-[14px] font-medium font-mono text-primario truncate">{n.node_id_texto}</span>
            </span>
            <span class="flex items-center gap-2.5 shrink-0">
              <span class="flex items-center gap-1">
                <StatusBadge estado={n.estado === 'ok' ? 'no_identificado' : n.estado} bat={n.bat_pct} temp={n.temp_c} />
              </span>
              <span class="text-[13px] text-secundario w-11 text-right tabular-nums">{edad(segundosDesde(n.ultimo_contacto))}</span>
              <span class="text-[13px] text-secundario w-[58px] text-right tabular-nums">{n.bat_pct === null ? '—' : `${n.bat_pct}%`}</span>
            </span>
          </button>
        {/each}
      </section>
    {/if}

    {#each lista as g (g.cuadrilla?.id ?? 'pm')}
      <div class="mb-0.5" data-testid="grupo-cuadrilla">
        <CrewHeader cuadrilla={g.cuadrilla} />
        {#each g.filas as b (b.bombero_id)}
          <FirefighterRow bombero={b} enfocado={enfocado === `bombero:${b.bombero_id}`} onenfocar={() => onenfocar(`bombero:${b.bombero_id}`)} />
        {/each}
      </div>
    {:else}
      <p class="p-4 text-sm text-secundario">Sin bomberos enlazados en el incidente.</p>
    {/each}
  </div>

  {#if antiguos}
    <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
  {/if}
</aside>
