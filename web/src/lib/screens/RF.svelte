<script lang="ts">
  // Vista Técnica de Radiofrecuencia (SW-UI-03), con barras compartidas y contenido de PanelRF.
  import PanelRF from '../components/PanelRF.svelte';
  import OperationalFooter from '../components/OperationalFooter.svelte';
  import OperationalHeader from '../components/OperationalHeader.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import { cancelarSeleccionMapa } from '../stores/modal.svelte';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();
</script>

<div class="h-screen overflow-hidden flex flex-col bg-lienzo" data-testid="pantalla-rf">
  <OperationalHeader
    {oncambiarperfil}
    seleccionando={false}
    oncancelarseleccion={cancelarSeleccionMapa}
  />
  <div class="max-w-6xl w-full mx-auto px-4 sm:px-6 shrink-0">
    <PilaMayday />
  </div>
  <main class="flex-1 min-h-0 overflow-y-auto">
    <div class="max-w-6xl w-full mx-auto p-4 sm:p-6">
      <PanelRF />
    </div>
  </main>
  <OperationalFooter vista="rf" mostrarListaActual={true} />
</div>
