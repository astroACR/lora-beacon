<script lang="ts">
  // Pantalla 2 (D89): opera junto a Pantalla 1 (Split Laptop o Tablet + Laptop con --lan).
  // Muestra Panel 2 (Asignación y Cuadrillas) y Panel 3 (Técnico RF) en pestañas por defecto, con
  // opción de vista dividida en pantallas anchas (>= 1440 px). El beep sonoro corre solo en Pantalla 1,
  // pero Pantalla 2 conserva la alerta visual completa (tarjeta roja en Panel 2 + PilaMayday si está
  // abierto Panel 3, en vista dividida o ante un mayday sin cuadrilla asignada).
  import PanelCuadrillas from '../components/PanelCuadrillas.svelte';
  import PanelRF from '../components/PanelRF.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import TopBar from '../components/TopBar.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { alarmasOrdenadas, bomberos } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  let anchoVentana = $state(typeof window !== 'undefined' ? window.innerWidth : 1280);
  const permiteDividida = $derived(anchoVentana >= 1440);
  const vistaDividida = $derived(sesion.vistaDivididaSec && permiteDividida);

  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  const listaBomberos = $derived(bomberos(servidor.entidades));

  // Si hay algún mayday cuyo equipo no pertenece a una cuadrilla visible en tarjetas, o si el usuario
  // está mirando Panel 3 (RF) o la vista dividida, mostramos PilaMayday arriba en Pantalla 2.
  const maydaySinCuadrilla = $derived(
    alarmas.some((a) => {
      if (a.bombero_id === null) return true;
      const b = listaBomberos.find((x) => x.bombero_id === a.bombero_id);
      return !b || b.cuadrilla_id === null;
    }),
  );
  const mostrarPila = $derived(alarmas.length > 0 && (sesion.secTab === 'rf' || vistaDividida || maydaySinCuadrilla));
</script>

<svelte:window bind:innerWidth={anchoVentana} />

<div class="h-screen overflow-hidden flex flex-col bg-lienzo" data-testid="pantalla-secundaria">
  <TopBar {oncambiarperfil} />

  <div class="bg-superficie border-b border-suave px-3 sm:px-4 py-1.5 flex flex-wrap items-center justify-between gap-2 shrink-0">
    <div class="flex items-center gap-2" role="tablist" aria-label="Paneles de Pantalla 2">
      <button
        type="button"
        role="tab"
        aria-selected={vistaDividida || sesion.secTab === 'cuadrillas'}
        class="btn-base px-3 text-sm {vistaDividida || sesion.secTab === 'cuadrillas' ? 'btn-primario' : 'btn-secundario'}"
        onclick={() => {
          sesion.vistaDivididaSec = false;
          sesion.secTab = 'cuadrillas';
        }}
        data-testid="tab-sec-cuadrillas"
      >
        Panel 2 · Asignación y Cuadrillas
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={vistaDividida || sesion.secTab === 'rf'}
        class="btn-base px-3 text-sm {vistaDividida || sesion.secTab === 'rf' ? 'btn-primario' : 'btn-secundario'}"
        onclick={() => {
          sesion.vistaDivididaSec = false;
          sesion.secTab = 'rf';
        }}
        data-testid="tab-sec-rf"
      >
        Panel 3 · Técnico RF
      </button>
    </div>

    <div class="flex items-center gap-2">
      <span class="hidden md:inline text-xs text-secundario">
        Sincronizado en vivo · Audio de alerta en Pantalla 1
      </span>
      {#if permiteDividida}
        <button
          type="button"
          class="btn-base px-3 text-xs {vistaDividida ? 'btn-primario' : 'btn-secundario'}"
          onclick={() => (sesion.vistaDivididaSec = !sesion.vistaDivididaSec)}
          aria-pressed={vistaDividida}
          data-testid="toggle-vista-dividida"
        >
          {vistaDividida ? 'Vista dividida activa' : 'Vista dividida (2+3)'}
        </button>
      {/if}
    </div>
  </div>

  {#if mostrarPila}
    <div class="w-full px-3 sm:px-4 shrink-0" data-testid="pila-mayday-secundaria">
      <PilaMayday />
    </div>
  {/if}

  <main class="flex-1 min-h-0 flex flex-col overflow-hidden">
    {#if vistaDividida}
      <div class="flex-1 min-h-0 grid grid-cols-[minmax(0,1.35fr)_minmax(380px,0.9fr)] overflow-hidden" data-testid="sec-vista-dividida">
        <div class="min-w-0 min-h-0 flex flex-col overflow-hidden">
          <PanelCuadrillas />
        </div>
        <div class="min-w-0 min-h-0 overflow-y-auto border-l border-suave p-4">
          <PanelRF compacto={true} />
        </div>
      </div>
    {:else if sesion.secTab === 'cuadrillas'}
      <PanelCuadrillas />
    {:else}
      <div class="flex-1 min-h-0 overflow-y-auto">
        <div class="max-w-6xl w-full mx-auto p-4 sm:p-6">
          <PanelRF compacto={true} />
        </div>
      </div>
    {/if}
  </main>
</div>
