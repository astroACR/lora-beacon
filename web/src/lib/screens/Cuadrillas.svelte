<script lang="ts">
  // Panel Personal: mantiene maydays y asignación de cuadrillas con las barras compartidas.
  import PanelPersonal from '../components/PanelPersonal.svelte';
  import OperationalFooter from '../components/OperationalFooter.svelte';
  import OperationalHeader from '../components/OperationalHeader.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import { cancelarSeleccionMapa } from '../stores/modal.svelte';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();
</script>

<div class="h-screen overflow-hidden flex flex-col bg-lienzo" data-testid="pantalla-cuadrillas">
  <OperationalHeader
    {oncambiarperfil}
    seleccionando={false}
    oncancelarseleccion={cancelarSeleccionMapa}
  />
  <div class="w-full px-3 sm:px-4 shrink-0">
    <PilaMayday />
  </div>
  <main class="flex-1 min-h-0 flex flex-col overflow-hidden">
    <PanelPersonal />
  </main>
  <OperationalFooter vista="cuadrillas" mostrarListaActual={true} />
</div>
