<script lang="ts">
  // Avisos compactos en la columna del mapa, bajo los banners de mayday (D78): la lista de personal
  // no cambia de alto (SIS-UI-01).
  // * Equipos sin enlazar (SW-ASG-05): "Enlazar ahora" abre el modal del nodo tardío.
  // * No identificados (D47, D77): node_id, edad del último contacto, UTM, batería, modo, RSSI/SNR y
  //   la pista automática. Tocar la fila abre su tarjeta (Identificar nodo, Marcar ajeno).
  // * Ajenos (D77): sección plegada con su cantidad a la vista. Sus maydays nunca se ocultan: los
  //   banners no dependen de esta marca.
  import type { Nodo } from '../api/tipos';
  import { edad, horaServidor, textoPista, textoUtm } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { nodos, salud } from '../vista';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
  }
  let { enfocado, onenfocar }: Props = $props();

  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const desconocidos = $derived(nodos(servidor.entidades, 'no_identificado'));
  const noIdentificados = $derived(desconocidos.filter((n) => !n.ajeno));
  const ajenos = $derived(desconocidos.filter((n) => n.ajeno));
  let verAjenos = $state(false);

  // SIS-INT-03: sin enlace gateway–servidor no llega ningún paquete, así que los estados se quedan
  // quietos hasta que el motor marque SIN REPORTE. Con el servidor perdido (SIS-INT-04), este dato ya
  // no es confiable y manda el aviso de la barra.
  const enlace = $derived(salud(servidor.entidades));
  const sinGateway = $derived(enlace !== null && !enlace.conectado && servidor.conexion !== 'sin_conexion');
  const umbral = $derived(servidor.parametros?.umbral_sin_reporte_s ?? 0);
</script>

{#if sinGateway && enlace}
  <div class="mx-2.5 mt-2.5 p-2.5 rounded-lg border-2 bg-alerta-fondo border-alerta-texto text-xs text-alerta-texto flex items-start gap-2 shrink-0" role="alert" data-testid="aviso-sin-gateway">
    <span aria-hidden="true" class="font-bold">▲</span>
    <div>
      <div class="font-bold">
        {#if enlace.fuente === null}Sin fuente de datos: no hay gateway conectado al servidor
        {:else}Sin enlace con el gateway desde las {horaServidor(enlace.desde)} (hace {edad(segundosDesde(enlace.desde))}){/if}
      </div>
      <div>No llegan paquetes de los nodos: los estados no se actualizan y, a los {umbral} s del último contacto, cada bombero pasa a SIN REPORTE. Revisa el cable USB del gateway.</div>
    </div>
  </div>
{/if}

{#snippet filaNodo(n: Nodo)}
  {@const clave = `no_identificado:${n.node_id}`}
  {@const alarma = n.estado === 'mayday' || n.estado === 'cancelado_bombero'}
  <button
    type="button"
    class="w-full min-h-[44px] px-3 py-1.5 text-left border-t border-suave/60 cursor-pointer hover:bg-superficie-alt {alarma ? 'bg-mayday-fondo' : ''} {enfocado ===
    clave
      ? 'ring-2 ring-inset ring-accion'
      : ''}"
    onclick={() => onenfocar(clave)}
    data-testid="fila-no-identificado"
    data-node-id={n.node_id_texto}
  >
    <span class="flex items-center gap-2 text-[13px]">
      <StatusIcon estado="no_identificado" />
      <span class="font-mono font-semibold text-primario">{n.node_id_texto}</span>
      <StatusBadge estado={n.estado === 'ok' ? 'no_identificado' : n.estado} bat={n.bat_pct} temp={n.temp_c} />
      <span class="text-secundario">hace {edad(segundosDesde(n.ultimo_contacto))}</span>
      <span class="text-secundario">· Bat {n.bat_pct === null ? '—' : `${n.bat_pct}%`}</span>
      {#if n.modo}<span class="text-secundario">· {n.modo}</span>{/if}
    </span>
    <span class="block text-[11px] text-secundario truncate">
      {n.posicion ? textoUtm(n.posicion.utm) : 'sin posición'}
      · {n.rssi === null ? 'sin datos de radio' : `RSSI ${n.rssi} dBm · SNR ${n.snr ?? '—'} dB`}
      {#if n.pistas.length}· <strong class="text-primario" data-testid="pista-aviso">Pista: {textoPista(n.pistas[0], n.node_id_texto ?? '')}</strong>{/if}
    </span>
  </button>
{/snippet}

{#each sinEnlazar as n (n.dispositivo_id)}
  <div class="mx-2.5 mt-2.5 p-2.5 rounded-lg border-2 flex items-center justify-between gap-2 bg-alerta-fondo border-alerta shrink-0" data-testid="sin-enlazar">
    <div class="text-xs text-alerta-texto flex items-start gap-2">
      <span aria-hidden="true" class="font-bold">▲</span>
      <div>
        <div class="font-bold">Nodo sin enlazar detectado: {n.dispositivo_id}</div>
        <div>Debe enlazarse y salir en cuadrilla nueva (nunca solo).</div>
      </div>
    </div>
    <div class="flex items-center gap-2 shrink-0">
      {#if n.estado === 'bateria_baja' || n.insignias.includes('bateria_baja')}<StatusBadge estado="bateria_baja" bat={n.bat_pct} />{/if}
      <button
        type="button"
        class="btn-base btn-primario px-3 text-xs"
        onclick={() => abrirModal({ tipo: 'nodo_tardio', dispositivo_id: n.dispositivo_id! })}
        data-testid="enlazar-ahora"
      >
        Enlazar ahora
      </button>
    </div>
  </div>
{/each}

{#if noIdentificados.length}
  <section class="mx-2.5 mt-2.5 rounded-lg border-2 border-fuerte bg-superficie overflow-hidden shrink-0" data-testid="no-identificados">
    <div class="px-3 py-1.5 flex items-center justify-between gap-2 bg-superficie-alt">
      <span class="flex items-center gap-2 text-[13px] font-bold text-primario">
        <StatusIcon estado="no_identificado" /> No identificados ({noIdentificados.length})
      </span>
      <span class="text-[11px] text-secundario">Toca uno para identificarlo</span>
    </div>
    {#each noIdentificados as n (n.node_id)}{@render filaNodo(n)}{/each}
  </section>
{/if}

{#if ajenos.length}
  <section class="mx-2.5 mt-2.5 rounded-lg border border-suave bg-superficie overflow-hidden shrink-0" data-testid="ajenos">
    <button
      type="button"
      class="w-full min-h-[44px] px-3 flex items-center justify-between gap-2 text-[13px] font-semibold text-secundario cursor-pointer hover:bg-superficie-alt"
      onclick={() => (verAjenos = !verAjenos)}
      aria-expanded={verAjenos}
      data-testid="ver-ajenos"
    >
      <span>Ajenos ({ajenos.length}) · sus maydays se siguen mostrando</span>
      <span aria-hidden="true">{verAjenos ? '▾' : '▸'}</span>
    </button>
    {#if verAjenos}
      {#each ajenos as n (n.node_id)}{@render filaNodo(n)}{/each}
    {/if}
  </section>
{/if}
