<script lang="ts">
  // Confirmación rápida antes de sacar o traspasar a un bombero que está en una cuadrilla desplegada
  // o es su líder (D89, coherente con D56, D58, D59 y D63).
  import { contextoConfirmacion, ejecutarMovimientoDirecto } from '../movimiento_cuadrilla';
  import { cerrarModal } from '../stores/modal.svelte';
  import Modal from './Modal.svelte';

  interface Props {
    bombero_id: number;
    destino_cuadrilla_id: number | null;
  }
  let { bombero_id, destino_cuadrilla_id }: Props = $props();

  const ctx = $derived(contextoConfirmacion(bombero_id, destino_cuadrilla_id));
  let enviando = $state(false);

  async function confirmar(): Promise<void> {
    enviando = true;
    const ok = await ejecutarMovimientoDirecto(bombero_id, destino_cuadrilla_id);
    enviando = false;
    if (ok) cerrarModal();
  }
</script>

<Modal titulo="Confirmar cambio de cuadrilla" oncerrar={cerrarModal} testid="modal-confirmar-movimiento" ancho="md">
  {#if ctx}
    <div class="space-y-3">
      <div class="p-3 rounded-xl bg-alerta-fondo text-alerta-texto border-2 border-alerta text-sm space-y-1">
        <p class="font-bold">
          {ctx.bombero.nombre} ({ctx.bombero.dispositivo_id})
          {#if ctx.esDesplegada && ctx.esLider}
            es líder de la cuadrilla desplegada {ctx.origen.nombre}.
          {:else if ctx.esDesplegada}
            está desplegado en la cuadrilla {ctx.origen.nombre}.
          {:else}
            es líder de la cuadrilla {ctx.origen.nombre}.
          {/if}
        </p>
        <p>
          {#if ctx.destino}
            Al moverlo pasará a <strong>{ctx.destino.nombre}</strong>{ctx.destino.desplegada_desde ? ' (desplegada)' : ' (replegada en PM)'}.
          {:else}
            Al retirarlo quedará en <strong>Sin asignar · en PM</strong>.
          {/if}
          {#if ctx.esLider}
            La cuadrilla {ctx.origen.nombre} quedará sin líder hasta que designes uno nuevo.
          {/if}
        </p>
      </div>
      <p class="text-xs text-secundario">El cambio de pertenencia queda registrado en la bitácora con hora y perfil (SW-ASG-03, SW-ASG-04).</p>
    </div>
  {:else}
    <p class="text-sm text-secundario">El estado de este bombero cambió; cierra este diálogo para continuar.</p>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" disabled={enviando} onclick={cerrarModal}>Cancelar</button>
    {#if ctx}
      <button type="button" class="btn-base btn-primario" disabled={enviando} onclick={confirmar} data-testid="confirmar-movimiento">
        Confirmar cambio
      </button>
    {/if}
  {/snippet}
</Modal>
