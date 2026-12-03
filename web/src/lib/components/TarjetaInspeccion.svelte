<script lang="ts">
  // Tarjeta de inspección de un nodo elegido en el mapa o en la lista. A8: el último contacto
  // (del que depende el estado) y la antigüedad de la posición son datos separados.
  // Acciones (P5), con botones de 44 px:
  // * Bombero: "Asignar / Cambiar cuadrilla" abre "Armar cuadrilla" con él elegido (A10, SW-ASG-01),
  //   "Cambiar equipo" y "Quitar" (D63, D68).
  // * Sin enlazar: "Enlazar ahora" (SW-ASG-05).
  // * No identificado: la pista automática, "Identificar nodo" y "Marcar ajeno" o "Deshacer ajeno"
  //   (D77, SW-ASG-06).
  import { operar, textoError } from '../acciones';
  import type { Bombero, Nodo } from '../api/tipos';
  import { edad, textoPista, textoUtm } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { cuadrillas } from '../vista';
  import StatusBadge from './StatusBadge.svelte';

  interface Props {
    clave: string;
    oncerrar: () => void;
  }
  let { clave, oncerrar }: Props = $props();

  const entidad = $derived(servidor.entidades[clave] as Bombero | Nodo | undefined);
  const titulo = $derived.by(() => {
    const e = entidad;
    if (!e) return '';
    if (e.tipo === 'bombero') return `${e.nombre} (${e.dispositivo_id})`;
    if (e.tipo === 'no_identificado') return `${e.node_id_texto} · no identificado`;
    if (e.tipo === 'sin_enlazar') return `${e.dispositivo_id} · sin enlazar`;
    return `${e.dispositivo_id} · ${e.tipo_dispositivo === 'gateway' ? 'gateway (PM)' : 'repetidor'}`;
  });
  const cuadrilla = $derived.by(() => {
    const e = entidad;
    if (e?.tipo !== 'bombero' || e.cuadrilla_id === null) return null;
    const c = cuadrillas(servidor.entidades).find((x) => x.id === e.cuadrilla_id);
    return c ? (c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre) : null;
  });
  let enviando = $state(false);

  async function marcarAjeno(n: Nodo, ajeno: boolean): Promise<void> {
    enviando = true;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(n.node_id_texto ?? String(n.node_id))}/ajeno`, { ajeno });
      avisar(
        ajeno
          ? `${n.node_id_texto} marcado como ajeno: pasa a "Ajenos". Sus maydays se siguen mostrando.`
          : `${n.node_id_texto} vuelve a "No identificados".`,
        'ok',
      );
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }
</script>

{#if entidad}
  {@const e = entidad}
  <div class="absolute bottom-3 left-3 z-10 bg-superficie border-2 border-fuerte rounded-xl p-3 shadow-lg w-80 text-xs max-h-[calc(100%-1.5rem)] overflow-y-auto" data-testid="tarjeta-inspeccion">
    <div class="flex items-center justify-between gap-2 mb-1">
      <span class="font-bold text-sm text-primario truncate">{titulo}</span>
      <button type="button" class="text-secundario hover:text-primario font-bold w-11 h-11 -mr-2 -my-2 cursor-pointer shrink-0" onclick={oncerrar} aria-label="Cerrar">✕</button>
    </div>
    <div class="text-secundario space-y-0.5">
      {#if e.estado !== 'ok'}
        <div class="flex flex-wrap gap-1 pb-0.5">
          <StatusBadge estado={e.estado} bat={e.bat_pct} temp={e.temp_c} />
          {#each e.insignias as i (i)}<StatusBadge estado={i} bat={e.bat_pct} temp={e.temp_c} secundaria />{/each}
        </div>
      {/if}
      {#if e.tipo === 'bombero'}
        <div>Cuadrilla: <strong class="text-primario">{cuadrilla ?? 'Sin asignar · en PM'}{e.lider ? ' (líder)' : ''}</strong></div>
      {/if}
      <div>UTM: <strong class="text-primario">{e.posicion ? textoUtm(e.posicion.utm) : 'sin posición'}</strong>{#if e.tipo === 'infra' && e.posicion_fuente}&nbsp;<span class="text-[11px]">({e.posicion_fuente === 'manual' ? 'manual' : 'GNSS'})</span>{/if}</div>
      <div data-testid="tarjeta-tiempos">
        Último contacto: <strong class="text-primario">{e.ultimo_contacto ? `hace ${edad(segundosDesde(e.ultimo_contacto))}` : 'nunca'}</strong>
        · Posición:
        <strong class="text-primario">
          {#if !e.posicion}—{:else if e.posicion.ts === null}antigüedad desconocida{:else}hace {edad(segundosDesde(e.posicion.ts))}{/if}
        </strong>
      </div>
      <div>
        Bat: <strong class="text-primario">{e.alimentacion_externa ? 'alimentación externa' : e.bat_pct === null ? '—' : `${e.bat_pct}%`}</strong>
        · Temp: <strong class="text-primario">{e.temp_c === null ? '—' : `${Math.round(e.temp_c)} °C`}</strong>
        {#if e.modo}· Modo: <strong class="text-primario">{e.modo}</strong>{/if}
      </div>
      <div>
        Enlace: {e.rssi === null ? 'sin datos de radio' : `RSSI ${e.rssi} dBm · SNR ${e.snr ?? '—'} dB (${e.hops ?? '—'} saltos)`}
      </div>
      {#if e.tipo === 'no_identificado'}
        {#each e.pistas as p (p.dispositivo_id)}
          <div class="font-semibold text-primario" data-testid="pista-tarjeta">Pista: {textoPista(p, e.node_id_texto ?? '')}.</div>
        {/each}
        {#if e.ajeno}<div class="font-semibold text-primario">Marcado como ajeno.</div>{/if}
      {/if}
    </div>

    {#if e.tipo === 'bombero'}
      <div class="mt-2.5 grid grid-cols-2 gap-2">
        <button
          type="button"
          class="btn-base btn-primario col-span-2 text-sm"
          onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [e.bombero_id] })}
          data-testid="asignar-cuadrilla"
        >
          Asignar / Cambiar cuadrilla
        </button>
        <button type="button" class="btn-base btn-secundario text-sm" onclick={() => abrirModal({ tipo: 'cambiar_equipo', dispositivo_id: e.dispositivo_id })} data-testid="cambiar-equipo">
          Cambiar equipo
        </button>
        <button type="button" class="btn-base btn-secundario text-sm" onclick={() => abrirModal({ tipo: 'quitar', dispositivo_id: e.dispositivo_id })} data-testid="quitar">
          Quitar
        </button>
      </div>
    {:else if e.tipo === 'sin_enlazar'}
      <button
        type="button"
        class="btn-base btn-primario w-full mt-2.5 text-sm"
        onclick={() => abrirModal({ tipo: 'nodo_tardio', dispositivo_id: e.dispositivo_id! })}
        data-testid="enlazar-ahora-tarjeta"
      >
        Enlazar ahora
      </button>
    {:else if e.tipo === 'no_identificado'}
      <div class="mt-2.5 grid grid-cols-2 gap-2">
        <button type="button" class="btn-base btn-primario text-sm" onclick={() => abrirModal({ tipo: 'identificar', node_id: e.node_id! })} data-testid="identificar-nodo">
          Identificar nodo
        </button>
        <button type="button" class="btn-base btn-secundario text-sm" disabled={enviando} onclick={() => marcarAjeno(e, !e.ajeno)} data-testid="marcar-ajeno">
          {e.ajeno ? 'Deshacer ajeno' : 'Marcar ajeno'}
        </button>
      </div>
    {:else if e.tipo === 'infra' && e.dispositivo_id}
      <button
        type="button"
        class="btn-base btn-secundario w-full mt-2.5 text-sm"
        onclick={() => abrirModal(e.tipo_dispositivo === 'gateway' ? { tipo: 'pm' } : { tipo: 'infra_pos', dispositivo_id: e.dispositivo_id! })}
        data-testid="editar-posicion-infra"
      >
        {e.tipo_dispositivo === 'gateway' ? 'Corregir posición del PM' : 'Editar posición manual'}
      </button>
    {/if}
  </div>
{/if}
