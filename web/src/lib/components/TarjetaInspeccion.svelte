<script lang="ts">
  // Tarjeta de inspección de un nodo elegido en el mapa o en la lista. A8: el último contacto
  // (del que depende el estado) y la antigüedad de la posición son datos separados.
  // "Asignar / Cambiar cuadrilla" y la selección desde el mapa (A10) llegan en P5.
  import type { Bombero, Nodo } from '../api/tipos';
  import { edad, textoUtm } from '../formato';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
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
</script>

{#if entidad}
  {@const e = entidad}
  <div class="absolute bottom-3 left-3 z-10 bg-superficie border-2 border-fuerte rounded-xl p-3 shadow-lg w-80 text-xs" data-testid="tarjeta-inspeccion">
    <div class="flex items-center justify-between gap-2 mb-1">
      <span class="font-bold text-sm text-primario truncate">{titulo}</span>
      <button type="button" class="text-secundario hover:text-primario font-bold px-1.5 cursor-pointer" onclick={oncerrar} aria-label="Cerrar">✕</button>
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
      <div>UTM: <strong class="text-primario">{e.posicion ? textoUtm(e.posicion.utm) : 'sin posición'}</strong></div>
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
    </div>
  </div>
{/if}
