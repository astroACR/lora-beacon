<script lang="ts">
  // Avisos críticos arriba del mapa (gateway desconectado) y notificaciones compactas en la esquina
  // inferior izquierda del mapa (nodos sin caracterizar, reinicios, conflictos y aviso de nodos no
  // identificados con acceso directo a su resolución en Panel Personal).
  import { operar, textoError } from '../acciones';
  import type { Bombero, MaydayDanado } from '../api/tipos';
  import { edad, horaServidor } from '../formato';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, maydaysDanados, nodos, salud } from '../vista';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    parte?: 'critico' | 'notificaciones' | 'todo';
  }
  let { parte = 'todo' }: Props = $props();

  const activos = $derived(bomberos(servidor.entidades));
  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const sinCaracterizar = $derived(activos.filter((b) => !b.caracterizado));
  const totalSinCaracterizar = $derived(sinCaracterizar.length + sinEnlazar.length);
  const conReinicio = $derived(activos.filter((b) => b.reinicio_sugerencia !== null));
  const conConflicto = $derived(activos.filter((b) => b.conflicto_servicio !== null));

  const desconocidos = $derived(nodos(servidor.entidades, 'no_identificado'));
  const danados = $derived(maydaysDanados(servidor.entidades)); // D112
  const noIdentificados = $derived(desconocidos.filter((n) => !n.ajeno));
  let procesando = $state<string | null>(null);

  const enlace = $derived(salud(servidor.entidades));
  const sinGateway = $derived(enlace !== null && !enlace.conectado && servidor.conexion !== 'sin_conexion');
  const umbral = $derived(servidor.parametros?.umbral_sin_reporte_s ?? 0);
  const p2Activa = $derived(servidor.pantallasSecundarias > 0);

  function irAResolverEnPersonal(): void {
    if (p2Activa) {
      avisar('Gestiona los nodos no identificados en la pantalla Personal (Pantalla 2).', 'info');
      return;
    }
    sesion.pantalla = 'cuadrillas';
  }

  async function descartarDanado(m: MaydayDanado): Promise<void> {
    procesando = `m:${m.node_id}`;
    try {
      await operar('POST', `/api/maydays-danados/${m.node_id}/descartar`);
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      procesando = null;
    }
  }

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

{#if (parte === 'critico' || parte === 'todo') && sinGateway && enlace}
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

{#if parte === 'notificaciones' || parte === 'todo'}
  <!-- D112: un mayday que llegó dañado no dispara la alerta de mayday; se avisa con su origen. -->
  {#each danados as m (m.node_id)}
    <div
      class="pointer-events-auto w-full px-2.5 py-2 rounded-lg border-2 border-alerta-texto bg-alerta-fondo text-xs text-alerta-texto shadow-md flex items-center justify-between gap-2"
      role="status"
      data-testid="notif-mayday-danado"
      data-node={m.node_id_texto}
    >
      <div class="min-w-0">
        <div class="font-bold">
          Mayday dañado de {m.nombre ?? (m.dispositivo_id ? `Nodo ${m.dispositivo_id}` : m.node_id_texto)}
        </div>
        <div class="text-[11px]">
          {horaServidor(m.ts)} · llegó incompleto: verifica por radio con el bombero{m.dispositivo_id ? ` (equipo ${m.dispositivo_id})` : ''}.
        </div>
      </div>
      <button
        type="button"
        class="px-2 py-1 rounded-md bg-superficie border border-suave text-primario font-bold text-[11px] whitespace-nowrap cursor-pointer shrink-0 disabled:opacity-50"
        disabled={procesando === `m:${m.node_id}`}
        onclick={() => descartarDanado(m)}
        data-testid="btn-descartar-mayday-danado"
      >
        Descartar
      </button>
    </div>
  {/each}

  {#if noIdentificados.length > 0}
    <div
      class="pointer-events-auto w-full px-2.5 py-2 rounded-lg border border-alerta bg-superficie/95 text-xs shadow-md flex items-center justify-between gap-2"
      role="status"
      data-testid="notif-no-identificados"
    >
      <div class="min-w-0">
        <div class="font-bold text-primario flex items-center gap-1.5">
          <StatusIcon estado="no_identificado" />
          <span>
            {noIdentificados.length === 1 ? '1 nodo no identificado' : `${noIdentificados.length} nodos no identificados`}
          </span>
        </div>
        <div class="text-[11px] font-mono text-secundario truncate">
          {noIdentificados.map((n) => n.node_id_texto).join(', ')}
        </div>
      </div>
      <button
        type="button"
        class="px-2 py-1 rounded-md bg-accion text-sobre-accion font-bold text-[11px] whitespace-nowrap cursor-pointer shrink-0"
        onclick={irAResolverEnPersonal}
        data-testid="btn-notif-resolver-personal"
      >
        {p2Activa ? 'Ver en P2' : 'Resolver en Personal →'}
      </button>
    </div>
  {/if}

  <!-- Píldoras discretas agrupadas (sin caracterizar, reinicios y conflictos) -->
  {#if totalSinCaracterizar > 0 || conReinicio.length > 0 || conConflicto.length > 0}
    <div class="flex flex-wrap items-center gap-1.5 w-full" data-testid="pildoras-avisos">
      {#if totalSinCaracterizar > 0}
        <span
          class="pointer-events-auto inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-superficie/95 border border-suave text-secundario shadow-sm"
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
          class="pointer-events-auto inline-flex flex-wrap items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs bg-superficie/95 border border-alerta text-primario shadow-sm"
          data-testid="pildora-reinicio"
          data-equipo={b.dispositivo_id}
        >
          <span class="font-semibold">
            ↻ Nodo <span class="font-mono">{b.dispositivo_id}</span> reiniciado · ¿Restaurar a
            <strong>{b.reinicio_sugerencia?.nombre}</strong>{b.reinicio_sugerencia?.numero_servicio ? ` (#${b.reinicio_sugerencia.numero_servicio})` : ''}?
          </span>
          <button
            type="button"
            class="px-2 py-0.5 rounded bg-accion text-sobre-accion font-bold text-[11px] cursor-pointer disabled:opacity-50"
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
          class="pointer-events-auto inline-flex flex-wrap items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs bg-alerta-fondo border border-alerta text-alerta-texto shadow-sm"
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
            class="px-2 py-0.5 rounded bg-accion text-sobre-accion font-bold text-[11px] cursor-pointer disabled:opacity-50"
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
{/if}
