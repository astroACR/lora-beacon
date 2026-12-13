<script lang="ts">
  import { horaServidor } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { cambiarTema, fijarRolPantalla, sesion, alternarListaManual } from '../stores/sesion.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { contadores, climaActual, incidente } from '../vista';
  import SelectorIncidente from './SelectorIncidente.svelte';

  interface Props {
    vista: 'operativa' | 'cuadrillas' | 'rf';
    mostrarListaActual: boolean;
    controlesMapa?: {
      acercar: () => void;
      alejar: () => void;
      encuadrarTodos: () => void;
    } | null;
    etiquetasMapa?: boolean;
    onalternaretiquetas?: () => void;
    haySatelite?: boolean;
    vistaMapa?: 'mapa' | 'satelite';
    oncambiarvista?: () => void;
  }
  let {
    vista,
    mostrarListaActual,
    controlesMapa = null,
    etiquetasMapa = false,
    onalternaretiquetas,
    haySatelite = false,
    vistaMapa = 'mapa',
    oncambiarvista,
  }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const clima = $derived(climaActual(servidor.entidades));
  const cuenta = $derived(contadores(servidor.entidades));
  const cierreBloqueado = $derived(cuenta.mayday > 0);
  const p2Activa = $derived(servidor.pantallasSecundarias > 0);
  const etiquetaClima = $derived.by(() => {
    if (!clima) return '+Clima';
    const partes = [
      clima.temp_c === null ? null : `${clima.temp_c} °C`,
      clima.humedad_pct === null ? null : `HR ${clima.humedad_pct}%`,
      clima.viento_kmh === null ? null : `Viento ${clima.viento_kmh} km/h${clima.viento_dir ? ` ${clima.viento_dir}` : ''}`,
      horaServidor(clima.ts_lectura),
    ];
    return partes.filter(Boolean).join(' · ');
  });

  function abrirVentanaP2(): void {
    const u = new URL(window.location.href);
    u.searchParams.set('pantalla', 'secundaria');
    window.open(u.toString(), 'lora_beacon_p2');
  }
</script>

<footer
  class="z-20 grid min-h-[56px] shrink-0 grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-2 border-t border-suave bg-superficie px-3 py-2"
  data-testid="barra-inferior-operativa"
>
  <div class="flex min-w-0 items-center gap-1.5 whitespace-nowrap">
    {#if inc}
      <button
        type="button"
        class="h-10 rounded-lg border border-suave bg-superficie-alt px-3 text-xs font-semibold text-primario hover:border-alerta disabled:cursor-not-allowed disabled:opacity-45"
        disabled={cierreBloqueado}
        title={cierreBloqueado ? 'No se puede cerrar con maydays sin cerrar' : 'Cerrar incidente y exportar SCI 211 / 204'}
        aria-label="Cerrar incidente"
        onclick={() => abrirModal({ tipo: 'cerrar_incidente' })}
        data-testid="cerrar-incidente"
      >
        Cerrar
      </button>
    {/if}
    <button
      type="button"
      class="h-10 max-w-56 truncate rounded-lg border border-suave bg-superficie-alt px-3 text-xs font-semibold text-primario hover:border-accion"
      onclick={() => abrirModal({ tipo: 'clima' })}
      title="Registrar o actualizar condiciones meteorológicas del puesto de mando"
      data-testid="clima-pill"
    >
      {etiquetaClima}
    </button>
    {#if vista === 'operativa' && controlesMapa}
      <div
        class="flex h-11 w-[392px] shrink-0 items-center gap-1 rounded-lg border border-suave bg-superficie-alt p-1"
        aria-label="Controles del mapa"
        data-testid="controles-mapa-footer"
      >
        <span class="shrink-0 px-1 text-[10px] font-bold uppercase tracking-wide text-secundario">Controles del mapa</span>
        <button
          type="button"
          class="h-9 w-9 shrink-0 rounded-md border border-suave bg-superficie text-lg text-primario"
          aria-label="Acercar"
          title="Acercar mapa"
          onclick={() => controlesMapa?.acercar()}
        >+</button>
        <button
          type="button"
          class="h-9 w-9 shrink-0 rounded-md border border-suave bg-superficie text-lg text-primario"
          aria-label="Alejar"
          title="Alejar mapa"
          onclick={() => controlesMapa?.alejar()}
        >−</button>
        <button
          type="button"
          class="h-9 shrink-0 rounded-md border border-suave bg-superficie px-2 text-[11px] font-semibold text-primario"
          title="Encuadrar todos los equipos"
          aria-label="Encuadrar a todos"
          onclick={() => controlesMapa?.encuadrarTodos()}
          data-testid="encuadrar"
        >Encuadrar</button>
        <button
          type="button"
          class="h-9 shrink-0 rounded-md border border-suave px-2 text-[11px] font-semibold {etiquetasMapa
            ? 'bg-accion text-sobre-accion'
            : 'bg-superficie text-primario'}"
          aria-pressed={etiquetasMapa}
          onclick={onalternaretiquetas}
          data-testid="toggle-etiquetas-mapa"
        >
          Etiquetas: {etiquetasMapa ? 'ON' : 'OFF'}
        </button>
        {#if !servidor.entidades.pm}
          <button
            type="button"
            class="h-9 shrink-0 rounded-md border border-suave bg-superficie px-2 text-[11px] font-semibold text-primario"
            onclick={() => abrirModal({ tipo: 'pm' })}
            title="Fijar manualmente la posición del puesto de mando"
            data-testid="marcar-pm-sin-gnss"
          >
            + Marcar PM
          </button>
        {/if}
        {#if haySatelite}
          <button
            type="button"
            class="h-9 shrink-0 rounded-md border border-suave bg-superficie px-2 text-[11px] font-semibold text-primario"
            onclick={oncambiarvista}
            aria-label="Cambiar vista del mapa"
            data-testid="vista-{vistaMapa}"
          >
            {vistaMapa === 'mapa' ? 'Satélite' : 'Mapa'}
          </button>
        {/if}
      </div>
    {:else}
      <div class="h-11 w-[392px] shrink-0" aria-hidden="true"></div>
    {/if}
  </div>

  <div class="flex items-center justify-self-center gap-1 rounded-xl border border-suave bg-superficie-alt p-1" role="navigation" aria-label="Paneles principales" data-testid="selector-paneles">
    <button
      type="button"
      class="h-9 rounded-lg px-3 text-xs font-semibold {vista === 'cuadrillas' ? 'bg-accion text-sobre-accion' : 'text-primario hover:bg-superficie'}"
      onclick={() => (sesion.pantalla = 'cuadrillas')}
      data-testid="nav-cuadrillas"
    >
      Personal
    </button>
    <button
      type="button"
      class="h-9 rounded-lg px-3 text-xs font-semibold {vista === 'operativa' ? 'bg-accion text-sobre-accion' : 'text-primario hover:bg-superficie'}"
      onclick={() => (sesion.pantalla = 'operativa')}
      data-testid="nav-mapa"
    >
      Mapa
    </button>
    <button
      type="button"
      class="h-9 rounded-lg px-3 text-xs font-semibold {vista === 'rf' ? 'bg-accion text-sobre-accion' : 'text-primario hover:bg-superficie'}"
      onclick={() => (sesion.pantalla = 'rf')}
      aria-label="Vista Técnica RF"
      data-testid="nav-rf"
    >
      RF
    </button>
  </div>

  <div class="flex min-w-0 items-center justify-self-end gap-1.5 whitespace-nowrap">
    <SelectorIncidente />
    {#if p2Activa}
      <span class="chip-barra font-bold bg-ok-fondo text-ok-texto border-ok/35" data-testid="badge-p2-activa">P2 activa</span>
      <button
        type="button"
        class="h-9 rounded-lg border border-suave bg-superficie-alt px-2 text-xs font-semibold text-primario"
        onclick={() => alternarListaManual(mostrarListaActual)}
        data-testid="toggle-lista-manual"
      >
        {mostrarListaActual ? 'Ocultar listas' : 'Mostrar listas'}
      </button>
    {:else}
      <button
        type="button"
        class="h-9 rounded-lg border border-suave bg-superficie-alt px-2 text-xs font-semibold text-primario"
        onclick={() => fijarRolPantalla('secundaria')}
        title="Cambiar este equipo a Pantalla 2 (Personal y RF)"
        data-testid="pasar-pantalla-2"
      >
        P2
      </button>
      <button
        type="button"
        class="h-9 rounded-lg border border-suave bg-superficie-alt px-2 text-xs font-semibold text-primario"
        onclick={abrirVentanaP2}
        title="Abrir Pantalla 2 en otra ventana"
        aria-label="Abrir Pantalla 2 en otra ventana"
        data-testid="abrir-ventana-p2"
      >
        ↗
      </button>
    {/if}
    <button
      type="button"
      title="Alternar modo claro/oscuro de alto contraste"
      class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-suave bg-superficie-alt text-lg text-primario"
      onclick={cambiarTema}
      data-testid="cambiar-tema"
    >
      {sesion.tema === 'light' ? '☾' : '☀'}
    </button>
  </div>
</footer>
