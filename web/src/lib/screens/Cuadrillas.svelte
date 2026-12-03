<script lang="ts">
  // Panel 2 en modo de 1 pantalla (D89): barra superior de 56 px con el selector de paneles,
  // banners de mayday arriba y la vista de asignación de personal y cuadrillas.
  import PanelCuadrillas from '../components/PanelCuadrillas.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import TopBar from '../components/TopBar.svelte';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();
</script>

<div class="h-screen overflow-hidden flex flex-col bg-lienzo" data-testid="pantalla-cuadrillas">
  <TopBar {oncambiarperfil} vista="cuadrillas" />
  <div class="w-full px-3 sm:px-4 shrink-0">
    <PilaMayday />
  </div>
  <main class="flex-1 min-h-0 flex flex-col overflow-hidden">
    <PanelCuadrillas />
  </main>
</div>
