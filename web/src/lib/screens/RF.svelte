<script lang="ts">
  // Pantalla 4: Vista Técnica de Radiofrecuencia (SW-UI-03). Monta el componente autocontenido
  // PanelRF junto con la barra superior de 56 px.
  import PanelRF from '../components/PanelRF.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import TopBar from '../components/TopBar.svelte';
  import { sesion } from '../stores/sesion.svelte';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  function irOperativa(): void {
    sesion.pantalla = 'operativa';
  }
</script>

<div class="h-screen overflow-hidden flex flex-col bg-lienzo" data-testid="pantalla-rf">
  <TopBar {oncambiarperfil} vista="rf" oncambiarvista={irOperativa} />
  <div class="max-w-6xl w-full mx-auto px-4 sm:px-6 shrink-0">
    <PilaMayday />
  </div>
  <main class="flex-1 min-h-0 overflow-y-auto">
    <div class="max-w-6xl w-full mx-auto p-4 sm:p-6">
      <PanelRF onvolver={irOperativa} />
    </div>
  </main>
</div>
