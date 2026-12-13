<script lang="ts">
  import type { Alarma, Bombero, Nodo } from '../api/tipos';
  import { reloj, servidor } from '../stores/servidor.svelte';
  import { alarmasOrdenadas, bomberos, nodos, salud } from '../vista';
  import AvisosColumna from './AvisosColumna.svelte';
  import PilaMayday from './PilaMayday.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    oncentrar: (alarma: Alarma) => void;
  }
  let { enfocado, onenfocar, oncentrar }: Props = $props();

  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  const personas = $derived(
    bomberos(servidor.entidades).filter((b) => b.estado !== 'ok' || b.insignias.length > 0 || b.alerta_t_zona),
  );
  const infraestructura = $derived(
    nodos(servidor.entidades, 'infra').filter((n) => n.estado !== 'ok' || n.insignias.length > 0),
  );
  const ajenosAlertados = $derived(
    nodos(servidor.entidades, 'no_identificado').filter((n) => n.ajeno && (n.estado !== 'ok' || n.insignias.length > 0)),
  );
  const enlace = $derived(salud(servidor.entidades));
  const sinServidor = $derived(servidor.conexion === 'sin_conexion');
  const haceServidor = $derived(Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000)));
  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const noIdentificados = $derived(nodos(servidor.entidades, 'no_identificado'));
  const hayAlertas = $derived(
    alarmas.length > 0 ||
      personas.length > 0 ||
      infraestructura.length > 0 ||
      sinServidor ||
      enlace?.conectado === false ||
      sinEnlazar.length > 0 ||
      noIdentificados.length > 0,
  );

  function claveInfraestructura(n: Nodo): string {
    return `infra:${n.dispositivo_id}`;
  }

  function enfocarBombero(b: Bombero): void {
    onenfocar(`bombero:${b.bombero_id}`);
  }
</script>

{#if hayAlertas}
  <aside
    class="flex min-h-0 max-h-[60vh] w-full shrink-0 flex-col overflow-hidden border-b border-suave bg-superficie lg:max-h-[60%]"
    aria-label="Alarmas"
    data-testid="panel-alarmas"
  >
    <h2 class="flex h-10 shrink-0 items-center gap-2 border-b border-suave px-3 text-sm font-bold text-primario">
      <span aria-hidden="true" class="text-alerta-texto">▲</span>
      Alarmas
    </h2>

    <div class="min-h-0 flex-1 overflow-y-auto" data-testid="lista-alertas">
      {#if alarmas.length}
        <section aria-label="Mayday">
          <h3 class="px-3 pt-2.5 text-xs font-bold uppercase tracking-wide text-secundario">Mayday</h3>
          <PilaMayday compacto {oncentrar} />
        </section>
      {/if}

      {#if sinServidor}
        <div class="mx-2.5 mt-2.5 rounded-lg border-2 border-alerta-texto bg-alerta px-2.5 py-2 text-xs font-bold text-sobre-alerta" role="alert" data-testid="alerta-sin-servidor">
          Sin conexión con el servidor · hace {haceServidor} s
        </div>
      {/if}

      <AvisosColumna />

      {#if personas.length || infraestructura.length || ajenosAlertados.length}
        <section class="mx-2.5 mt-2.5 overflow-hidden rounded-lg border border-suave bg-superficie" aria-label="Estados de personal y equipos">
          <h3 class="bg-superficie-alt px-3 py-2 text-xs font-bold uppercase tracking-wide text-secundario">Estados de personal y equipos</h3>
          {#each personas as b (b.bombero_id)}
            <button
              type="button"
              class="grid min-h-11 w-full grid-cols-[auto_minmax(0,1fr)] items-start gap-x-2 gap-y-0.5 border-t border-suave/60 px-2.5 py-1.5 text-left hover:bg-superficie-alt {enfocado === `bombero:${b.bombero_id}` ? 'ring-2 ring-inset ring-accion' : ''}"
              onclick={() => enfocarBombero(b)}
              data-testid="alerta-personal"
            >
              <span class="row-span-2 pt-0.5"><StatusIcon estado={b.estado} /></span>
              <span class="min-w-0 truncate text-xs font-semibold text-primario">{b.nombre}</span>
              <span class="flex min-w-0 flex-wrap gap-1" data-testid="alertas-integrante">
                {#if b.estado !== 'ok'}<StatusBadge estado={b.estado} bat={b.bat_pct} temp={b.temp_c} />{/if}
                {#each b.insignias as estado (estado)}<StatusBadge {estado} bat={b.bat_pct} temp={b.temp_c} secundaria />{/each}
                {#if b.alerta_t_zona}<span class="rounded bg-alerta px-1.5 py-0.5 text-[10px] font-bold text-sobre-alerta">Rotar</span>{/if}
              </span>
            </button>
          {/each}
          {#each infraestructura as n (n.dispositivo_id ?? n.node_id)}
            <button
              type="button"
              class="flex min-h-11 w-full items-center gap-2 border-t border-suave/60 px-2.5 py-1.5 text-left hover:bg-superficie-alt {enfocado === claveInfraestructura(n) ? 'ring-2 ring-inset ring-accion' : ''}"
              onclick={() => onenfocar(claveInfraestructura(n))}
              data-testid="alerta-infraestructura"
            >
              <StatusIcon estado={n.estado} />
              <span class="min-w-0 flex-1 truncate text-xs font-semibold text-primario">{n.dispositivo_id ?? 'Infraestructura'}</span>
              <span class="flex shrink-0 flex-wrap justify-end gap-1">
                {#if n.estado !== 'ok'}<StatusBadge estado={n.estado} bat={n.bat_pct} temp={n.temp_c} />{/if}
                {#each n.insignias as estado (estado)}<StatusBadge {estado} bat={n.bat_pct} temp={n.temp_c} secundaria />{/each}
              </span>
            </button>
          {/each}
          {#each ajenosAlertados as n (n.node_id)}
            <button
              type="button"
              class="flex min-h-11 w-full items-center gap-2 border-t border-suave/60 px-2.5 py-1.5 text-left hover:bg-superficie-alt {enfocado === `no_identificado:${n.node_id}` ? 'ring-2 ring-inset ring-accion' : ''}"
              onclick={() => onenfocar(`no_identificado:${n.node_id}`)}
              data-testid="alerta-ajeno"
            >
              <StatusIcon estado={n.estado} />
              <span class="min-w-0 flex-1 truncate text-xs font-semibold text-primario">Ajeno · {n.node_id_texto}</span>
              <span class="flex shrink-0 flex-wrap justify-end gap-1">
                {#if n.estado !== 'ok'}<StatusBadge estado={n.estado} bat={n.bat_pct} temp={n.temp_c} />{/if}
                {#each n.insignias as estado (estado)}<StatusBadge {estado} bat={n.bat_pct} temp={n.temp_c} secundaria />{/each}
              </span>
            </button>
          {/each}
        </section>
      {/if}
    </div>

    {#if sinServidor || enlace?.conectado === false}
      <p class="shrink-0 border-t border-suave px-3 py-2 text-[11px] text-secundario">
        {#if sinServidor}
          Los datos visibles pueden estar antiguos.
        {:else}
          El estado del personal no se actualizará hasta recuperar el enlace con el gateway.
        {/if}
      </p>
    {/if}
  </aside>
{/if}
