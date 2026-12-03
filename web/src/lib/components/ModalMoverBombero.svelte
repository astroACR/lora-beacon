<script lang="ts">
  // Alternativa táctil (≥ 48 px, D78) al arrastrar y soltar de Panel 2 para asignar o mover a un
  // bombero hacia otra cuadrilla, devolverlo a "Sin asignar · en PM" o armar una cuadrilla nueva.
  import { buscarBombero, solicitarMovimientoBombero } from '../movimiento_cuadrilla';
  import { abrirModal, cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { cuadrillas } from '../vista';
  import Modal from './Modal.svelte';

  interface Props {
    bombero_id: number;
  }
  let { bombero_id }: Props = $props();

  const b = $derived(buscarBombero(bombero_id));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  let enviando = $state(false);

  async function elegir(destinoId: number | null): Promise<void> {
    enviando = true;
    await solicitarMovimientoBombero(bombero_id, destinoId);
    enviando = false;
  }
</script>

<Modal
  titulo={b ? `Asignar o mover · ${b.dispositivo_id} ${b.nombre}` : 'Mover bombero'}
  oncerrar={cerrarModal}
  testid="modal-mover-bombero"
  ancho="md"
>
  {#if b}
    <p class="text-xs text-secundario mb-3">
      Selección táctil (≥ 48 px) equivalente al arrastrar y soltar. Si el bombero está en una cuadrilla desplegada o es su líder, te pedirá confirmación antes de moverlo.
    </p>

    <div class="space-y-2">
      {#each listaCuadrillas as c (c.id)}
        {@const esActual = b.cuadrilla_id === c.id}
        <button
          type="button"
          class="w-full min-h-[48px] px-3 py-2 rounded-xl border-[1.5px] flex items-center justify-between gap-2 text-left transition cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed {esActual
            ? 'bg-superficie-alt border-fuerte'
            : 'bg-lienzo border-suave hover:border-accion'}"
          disabled={enviando || esActual}
          onclick={() => elegir(c.id)}
          data-testid="mover-a-cuadrilla-{c.id}"
        >
          <span class="min-w-0">
            <span class="block text-sm font-bold text-primario truncate">
              {c.nombre}{c.tarea ? ` · ${c.tarea}` : ''}
            </span>
            <span class="block text-xs text-secundario">
              {c.miembros.length} integrantes · {c.desplegada_desde ? 'Desplegada' : 'Replegada en PM'}
            </span>
          </span>
          <span class="px-2 py-0.5 rounded text-xs font-bold shrink-0 {esActual ? 'bg-superficie border border-suave text-secundario' : 'bg-ok-fondo text-ok-texto'}">
            {esActual ? 'Actual' : 'Elegir'}
          </span>
        </button>
      {/each}

      {#if b.cuadrilla_id !== null}
        <button
          type="button"
          class="w-full min-h-[48px] px-3 py-2 rounded-xl border-[1.5px] border-suave hover:border-accion bg-lienzo flex items-center justify-between gap-2 text-left cursor-pointer disabled:opacity-50"
          disabled={enviando}
          onclick={() => elegir(null)}
          data-testid="mover-a-pm"
        >
          <span>
            <span class="block text-sm font-bold text-primario">Devolver a Sin asignar · en PM</span>
            <span class="block text-xs text-secundario">Sale de su cuadrilla y queda disponible en el puesto de mando</span>
          </span>
          <span class="px-2 py-0.5 rounded text-xs font-bold bg-superficie-alt text-secundario border border-suave shrink-0">PM</span>
        </button>
      {/if}

      <button
        type="button"
        class="w-full min-h-[48px] px-3 py-2 rounded-xl border-2 border-dashed border-accion bg-superficie flex items-center justify-between gap-2 text-left cursor-pointer"
        disabled={enviando}
        onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [bombero_id] })}
        data-testid="mover-a-nueva-cuadrilla"
      >
        <span class="text-sm font-bold text-primario">+ Crear cuadrilla nueva con {b.nombre}</span>
      </button>
    </div>
  {:else}
    <p class="text-sm text-secundario">Este bombero ya no figura activo en el incidente.</p>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cerrar</button>
  {/snippet}
</Modal>
