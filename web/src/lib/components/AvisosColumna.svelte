<script lang="ts">
  // Avisos compactos y discretos en la columna del mapa, bajo los banners de mayday (D78):
  // * Píldora agrupada mínima: "N nodos sin caracterizar" (sin interrumpir al CI).
  // * Píldora de reinicio: "↻ Nodo X reiniciado · ¿Restaurar a Nombre (#N)?" con [Restaurar] [Ignorar].
  // * Píldora de conflicto telemetría vs. manual con [Mantener PM] [Usar tablet].
  // * Se mantienen el aviso de gateway desconectado y nodos no identificados / ajenos (D47, D77).
  import { operar, textoError } from '../acciones';
  import type { Bombero, Nodo } from '../api/tipos';
  import { edad, horaServidor, textoPista, textoUtm } from '../formato';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, nodos, salud } from '../vista';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
  }
  let { enfocado, onenfocar }: Props = $props();

  const activos = $derived(bomberos(servidor.entidades));
  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const sinCaracterizar = $derived(activos.filter((b) => !b.caracterizado));
  const totalSinCaracterizar = $derived(sinCaracterizar.length + sinEnlazar.length);
  const conReinicio = $derived(activos.filter((b) => b.reinicio_sugerencia !== null));
  const conConflicto = $derived(activos.filter((b) => b.conflicto_servicio !== null));

  const desconocidos = $derived(nodos(servidor.entidades, 'no_identificado'));
  const noIdentificados = $derived(desconocidos.filter((n) => !n.ajeno));
  const ajenos = $derived(desconocidos.filter((n) => n.ajeno));
  let verAjenos = $state(false);
  let procesando = $state<string | null>(null);

  const enlace = $derived(salud(servidor.entidades));
  const sinGateway = $derived(enlace !== null && !enlace.conectado && servidor.conexion !== 'sin_conexion');
  const umbral = $derived(servidor.parametros?.umbral_sin_reporte_s ?? 0);

  async function resolverReinicio(b: Bombero, accion: 'restaurar' | 'ignorar'): Promise<void> {
    if (!b.dispositivo_id) return;
    procesando = `r:${b.dispositivo_id}`;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(b.dispositivo_id)}/resolver-reinicio`, { accion });
      avisar(accion === 'restaurar' ? `Caracterización restaurada en Nodo ${b.dispositivo_id}.` : `Aviso de reinicio descartado.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      procesando = null;
    }
  }

  async function resolverConflicto(b: Bombero, accion: 'mantener_manual' | 'usar_telemetria'): Promise<void> {
    if (!b.dispositivo_id) return;
    procesando = `c:${b.dispositivo_id}`;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(b.dispositivo_id)}/resolver-conflicto`, { accion });
      avisar(
        accion === 'usar_telemetria'
          ? `Nodo ${b.dispositivo_id} actualizado desde tablet OBAC.`
          : `Se mantiene la asignación manual del PM en Nodo ${b.dispositivo_id}.`,
        'ok',
      );
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      procesando = null;
    }
  }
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

<!-- Píldoras discretas agrupadas (sin caracterizar, reinicios y conflictos) -->
{#if totalSinCaracterizar > 0 || conReinicio.length > 0 || conConflicto.length > 0}
  <div class="mx-2.5 mt-2 flex flex-wrap items-center gap-1.5 shrink-0" data-testid="pildoras-avisos">
    {#if totalSinCaracterizar > 0}
      <span
        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-superficie border border-suave text-secundario shadow-xs"
        data-testid="pildora-sin-caracterizar"
      >
        <span class="w-2 h-2 rounded-full bg-alerta inline-block"></span>
        <span>
          <strong class="text-primario">{totalSinCaracterizar}</strong>
          {totalSinCaracterizar === 1 ? 'nodo sin caracterizar' : 'nodos sin caracterizar'}
        </span>
      </span>
    {/if}

    {#each conReinicio as b (b.bombero_id)}
      <div
        class="inline-flex flex-wrap items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs bg-superficie border border-alerta text-primario shadow-xs"
        data-testid="pildora-reinicio"
        data-equipo={b.dispositivo_id}
      >
        <span class="font-semibold">
          ↻ Nodo <span class="font-mono">{b.dispositivo_id}</span> reiniciado · ¿Restaurar a
          <strong>{b.reinicio_sugerencia?.nombre}</strong>{b.reinicio_sugerencia?.numero_servicio ? ` (#${b.reinicio_sugerencia.numero_servicio})` : ''}?
        </span>
        <button
          type="button"
          class="px-2 py-0.5 rounded bg-accion text-sobre-primaria font-bold text-[11px] cursor-pointer disabled:opacity-50"
          disabled={procesando === `r:${b.dispositivo_id}`}
          onclick={() => resolverReinicio(b, 'restaurar')}
          data-testid="btn-restaurar-reinicio"
        >
          Restaurar
        </button>
        <button
          type="button"
          class="px-2 py-0.5 rounded bg-superficie-alt border border-suave text-secundario font-semibold text-[11px] cursor-pointer disabled:opacity-50"
          disabled={procesando === `r:${b.dispositivo_id}`}
          onclick={() => resolverReinicio(b, 'ignorar')}
          data-testid="btn-ignorar-reinicio"
        >
          Ignorar
        </button>
      </div>
    {/each}

    {#each conConflicto as b (b.bombero_id)}
      <div
        class="inline-flex flex-wrap items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs bg-alerta-fondo border border-alerta text-alerta-texto shadow-xs"
        data-testid="pildora-conflicto"
        data-equipo={b.dispositivo_id}
      >
        <span class="font-semibold">
          Conflicto en Nodo <span class="font-mono">{b.dispositivo_id}</span>: PM tiene <strong>{b.nombre}</strong> vs. tablet <strong>{b.conflicto_servicio?.nombre} (#{b.conflicto_servicio?.numero_servicio})</strong>
        </span>
        <button
          type="button"
          class="px-2 py-0.5 rounded bg-superficie border border-suave text-primario font-bold text-[11px] cursor-pointer disabled:opacity-50"
          disabled={procesando === `c:${b.dispositivo_id}`}
          onclick={() => resolverConflicto(b, 'mantener_manual')}
          data-testid="btn-mantener-pm"
        >
          Mantener PM
        </button>
        <button
          type="button"
          class="px-2 py-0.5 rounded bg-accion text-sobre-primaria font-bold text-[11px] cursor-pointer disabled:opacity-50"
          disabled={procesando === `c:${b.dispositivo_id}`}
          onclick={() => resolverConflicto(b, 'usar_telemetria')}
          data-testid="btn-usar-tablet"
        >
          Usar tablet
        </button>
      </div>
    {/each}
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
