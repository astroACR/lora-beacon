<script lang="ts">
  // El modal abierto, si hay uno (stores/modal.svelte.ts). Cada uno se vuelve a crear al abrirse, así
  // no arrastra lo escrito de una vez anterior.
  import { modal } from '../stores/modal.svelte';
  import ModalBuildCrew from './ModalBuildCrew.svelte';
  import ModalChangeDevice from './ModalChangeDevice.svelte';
  import ModalCloseMayday from './ModalCloseMayday.svelte';
  import ModalDissolveCrew from './ModalDissolveCrew.svelte';
  import ModalIdentifyNode from './ModalIdentifyNode.svelte';
  import ModalLateNode from './ModalLateNode.svelte';
  import ModalUnlink from './ModalUnlink.svelte';
</script>

{#if modal.actual}
  {@const m = modal.actual}
  {#key m}
    {#if m.tipo === 'cerrar_mayday'}
      <ModalCloseMayday alarma_id={m.alarma_id} />
    {:else if m.tipo === 'cuadrilla'}
      <ModalBuildCrew destino={m.destino} preseleccion={m.preseleccion} />
    {:else if m.tipo === 'nodo_tardio'}
      <ModalLateNode dispositivo_id={m.dispositivo_id} />
    {:else if m.tipo === 'quitar'}
      <ModalUnlink dispositivo_id={m.dispositivo_id} />
    {:else if m.tipo === 'cambiar_equipo'}
      <ModalChangeDevice dispositivo_id={m.dispositivo_id} />
    {:else if m.tipo === 'identificar'}
      <ModalIdentifyNode node_id={m.node_id} />
    {:else if m.tipo === 'disolver'}
      <ModalDissolveCrew cuadrilla_id={m.cuadrilla_id} />
    {/if}
  {/key}
{/if}
