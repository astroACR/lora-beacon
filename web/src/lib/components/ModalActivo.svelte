<script lang="ts">
  // El modal abierto, si hay uno (stores/modal.svelte.ts). Cada uno se vuelve a crear al abrirse, así
  // no arrastra lo escrito de una vez anterior.
  import { modal } from '../stores/modal.svelte';
  import ModalBuildCrew from './ModalBuildCrew.svelte';
  import ModalChangeDevice from './ModalChangeDevice.svelte';
  import ModalClima from './ModalClima.svelte';
  import ModalCloseIncident from './ModalCloseIncident.svelte';
  import ModalCloseMayday from './ModalCloseMayday.svelte';
  import ModalConfirmarMovimiento from './ModalConfirmarMovimiento.svelte';
  import ModalCuerpo from './ModalCuerpo.svelte';
  import ModalDissolveCrew from './ModalDissolveCrew.svelte';
  import ModalIdentifyNode from './ModalIdentifyNode.svelte';
  import ModalLateNode from './ModalLateNode.svelte';
  import ModalMoverBombero from './ModalMoverBombero.svelte';
  import ModalPosicionInfra from './ModalPosicionInfra.svelte';
  import ModalPosicionPM from './ModalPosicionPM.svelte';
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
    {:else if m.tipo === 'clima'}
      <ModalClima />
    {:else if m.tipo === 'pm'}
      <ModalPosicionPM lat={m.lat} lon={m.lon} />
    {:else if m.tipo === 'infra_pos'}
      <ModalPosicionInfra dispositivo_id={m.dispositivo_id} lat={m.lat} lon={m.lon} />
    {:else if m.tipo === 'cerrar_incidente'}
      <ModalCloseIncident />
    {:else if m.tipo === 'mover_bombero'}
      <ModalMoverBombero bombero_id={m.bombero_id} />
    {:else if m.tipo === 'confirmar_movimiento'}
      <ModalConfirmarMovimiento bombero_id={m.bombero_id} destino_cuadrilla_id={m.destino_cuadrilla_id} />
    {:else if m.tipo === 'configurar_cuerpo'}
      <ModalCuerpo />
    {/if}
  {/key}
{/if}
