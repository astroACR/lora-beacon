<script lang="ts">
  // Pila de maydays (D44, D65, D95):
  // * Con 1 mayday: muestra el banner completo actual (+ botón [Centrar] si aplica).
  // * Con ≥ 2 maydays: patrón Hero Prioritario + Cola Compacta Persistente (1 + N-1) con techo de
  //   altura acotado (≤ 270 px) para no tapar el mapa ni colapsar Personal/RF (D48).
  import { operar, textoError } from '../acciones';
  import type { Alarma, Utm } from '../api/tipos';
  import { distanciaRumbo, etiquetaPerfil, horaServidor, textoUtm } from '../formato';
  import { servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { alarmasOrdenadas, bomberos, cuadrillas, gateway, incidente, pmActual, tituloAlarma } from '../vista';
  import MaydayBanner from './MaydayBanner.svelte';

  interface Props {
    oncentrar?: (alarma: Alarma) => void;
    compacto?: boolean;
  }
  let { oncentrar, compacto = false }: Props = $props();

  let seleccionadaId = $state<number | null>(null);
  let reconociendoId = $state<number | null>(null);

  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  const hayIncidente = $derived(incidente(servidor.entidades) !== null);
  const listaBomberos = $derived(bomberos(servidor.entidades));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  const pm = $derived<Utm | null>(pmActual(servidor.entidades)?.posicion?.utm ?? gateway(servidor.entidades)?.posicion?.utm ?? null);
  const sinPerfil = $derived(sesion.perfil === null);

  const hero = $derived.by(() => {
    if (alarmas.length === 0) return null;
    if (seleccionadaId !== null) {
      const encontrada = alarmas.find((a) => a.id === seleccionadaId);
      if (encontrada) return encontrada;
    }
    return alarmas[0];
  });

  const cola = $derived(hero ? alarmas.filter((a) => a.id !== hero.id) : []);
  const activasCount = $derived(alarmas.filter((a) => a.estado === 'activa').length);

  $effect(() => {
    if (seleccionadaId !== null && !alarmas.some((a) => a.id === seleccionadaId)) {
      seleccionadaId = null;
    }
  });

  function seleccionar(a: Alarma): void {
    seleccionadaId = a.id;
    oncentrar?.(a);
  }

  async function reconocerCola(a: Alarma): Promise<void> {
    reconociendoId = a.id;
    try {
      await operar('POST', `/api/alarmas/${a.id}/reconocer`);
      avisar(`Alarma reconocida por ${etiquetaPerfil(sesion.perfil)}. Confirma en terreno antes de cerrar.`, 'warn');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    reconociendoId = null;
  }

  function resumenDistancia(a: Alarma): string {
    if (!a.posicion) return 'Sin posición';
    const utm = textoUtm(a.posicion.utm);
    if (!pm) return utm;
    const { metros, rumbo } = distanciaRumbo(pm, a.posicion.utm);
    return `${utm} · ${metros} m ${rumbo}`;
  }
</script>

{#if alarmas.length === 1}
  <MaydayBanner alarma={alarmas[0]} {oncentrar} {compacto} />
  {#if hayIncidente}
    <div
      class="mx-2.5 mt-1.5 px-3 py-1.5 rounded-lg bg-superficie border border-fuerte text-xs font-semibold text-primario shrink-0"
      data-testid="motivo-cierre-bloqueado"
    >
      Cierre del incidente deshabilitado: hay un mayday sin cerrar (ciérralo con «Emergencia superada»).
    </div>
  {/if}
{:else if alarmas.length >= 2 && hero}
  <div class="shrink-0 flex flex-col" data-testid="pila-mayday-compacta">
    <div
      class="mx-2.5 mt-1.5 px-2.5 py-1 rounded-lg bg-superficie border border-mayday flex flex-wrap items-center justify-between gap-2 text-xs"
      data-testid="resumen-pila-mayday"
    >
      <div class="flex items-center gap-2 min-w-0">
        <span class="px-1.5 py-0.5 rounded font-bold bg-mayday text-sobre-mayday tabular-nums {activasCount > 0 ? 'mayday-blink' : ''}">
          {alarmas.length} MAYDAYS · {activasCount} SIN RECONOCER
        </span>
        {#if hayIncidente}
          <span class="font-semibold text-primario truncate" data-testid="motivo-cierre-bloqueado">
            Cierre bloqueado: {alarmas.length} maydays sin cerrar
          </span>
        {/if}
      </div>
      {#if activasCount > 0 && hero.estado !== 'activa'}
        <button
          type="button"
          class="px-2 py-0.5 rounded font-bold bg-mayday-fondo text-mayday-texto border border-mayday cursor-pointer"
          onclick={() => (seleccionadaId = null)}
        >
          Ver activa prioritaria
        </button>
      {/if}
    </div>

    <MaydayBanner alarma={hero} {oncentrar} compacto />

    <div class="mx-2.5 mt-1 max-h-[98px] overflow-y-auto space-y-1 pr-0.5" data-testid="cola-mayday">
      {#each cola as a (a.id)}
        {@const cancelada = a.estado === 'cancelada'}
        <div
          class="min-h-[46px] px-2.5 py-0.5 rounded-lg bg-mayday-fondo border-2 border-mayday flex items-center justify-between gap-2 {cancelada
            ? 'border-dashed'
            : 'border-solid'} {a.estado === 'activa' ? 'mayday-blink' : ''}"
          data-testid="banner-mayday"
          data-estado={a.estado}
          data-alarma={a.id}
        >
          <button
            type="button"
            class="flex-1 min-w-0 flex items-center gap-2 text-left cursor-pointer py-1"
            onclick={() => seleccionar(a)}
            title="Mostrar detalle completo y centrar en mapa"
          >
            <span
              class="px-2 py-0.5 rounded text-[11px] font-bold shrink-0 {cancelada
                ? 'bg-superficie text-mayday-texto border border-mayday'
                : a.estado === 'reconocida'
                  ? 'bg-superficie text-mayday-texto border border-fuerte'
                  : 'bg-mayday text-sobre-mayday'}"
            >
              {cancelada ? 'CANCELADO' : a.estado === 'reconocida' ? 'ACK' : 'MAYDAY'}
            </span>
            <div class="min-w-0 flex-1 text-mayday-texto">
              <div class="text-xs font-bold truncate" data-testid="banner-titulo">
                {tituloAlarma(a, listaBomberos, listaCuadrillas)}
              </div>
              <div class="text-[11px] font-medium truncate">
                {resumenDistancia(a)}
                {#if cancelada}
                  · Cancelado por el bombero {horaServidor(a.ts_cancelacion)}
                {:else if a.estado === 'reconocida'}
                  · Reconocido {horaServidor(a.ts_ack)}
                {/if}
              </div>
            </div>
          </button>

          {#if a.estado === 'activa'}
            <button
              type="button"
              class="btn-base btn-alarma px-3 text-xs shrink-0"
              disabled={sinPerfil || reconociendoId === a.id}
              onclick={() => reconocerCola(a)}
              data-testid="reconocer"
            >
              Reconocer
            </button>
          {/if}
        </div>
      {/each}
    </div>
    {#if hayIncidente}
      <div
        class="mx-2.5 mt-1.5 px-3 py-1.5 rounded-lg bg-superficie border border-fuerte text-xs font-semibold text-primario"
        data-testid="motivo-cierre-bloqueado"
      >
        Cierre del incidente deshabilitado: hay {alarmas.length === 1 ? 'un mayday sin cerrar' : `${alarmas.length} maydays sin cerrar`} (ciérralo con «Emergencia superada», D49).
      </div>
    {/if}
  </div>
{/if}
