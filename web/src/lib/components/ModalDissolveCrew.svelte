<script lang="ts">
  // "Disolver cuadrilla" (ruta agregada en P5): sus integrantes quedan sin cuadrilla, en el PM, y
  // siguen en la lista. Si está desplegada, el servidor responde primero el aviso de D59 (hora de
  // despliegue, integrantes, tarea y zona aproximada) y solo con la confirmación la repliega a esta
  // hora y la disuelve.
  import { ErrorApi, operar, textoError } from '../acciones';
  import type { Cuadrilla, Utm } from '../api/tipos';
  import { horaServidor, textoUtm } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import Modal from './Modal.svelte';

  interface Props {
    cuadrilla_id: number;
  }
  let { cuadrilla_id }: Props = $props();

  interface AvisoD59 {
    nombre: string;
    tarea: string | null;
    desplegada_desde: string | null;
    integrantes: { nombre: string; dispositivo_id: string }[];
    zona_aproximada: { utm: Utm; posiciones: number } | null;
  }

  const cuadrilla = $derived(servidor.entidades[`cuadrilla:${cuadrilla_id}`] as Cuadrilla | undefined);
  // svelte-ignore state_referenced_locally
  const nombre = cuadrilla ? (cuadrilla.tarea ? `${cuadrilla.nombre} · ${cuadrilla.tarea}` : cuadrilla.nombre) : `cuadrilla ${cuadrilla_id}`;
  let aviso = $state<AvisoD59 | null>(null);
  let enviando = $state(false);

  async function disolver(confirmar: boolean): Promise<void> {
    enviando = true;
    try {
      await operar('POST', `/api/cuadrillas/${cuadrilla_id}/disolver`, { confirmar });
      avisar(`Cuadrilla "${nombre}" disuelta: sus integrantes quedan en el PM.`, 'ok');
      cerrarModal();
      return;
    } catch (e) {
      if (e instanceof ErrorApi && e.codigo === 'cuadrillas_desplegadas') {
        aviso = (e.detalle.cuadrillas as AvisoD59[])[0] ?? null;
      } else {
        avisar(textoError(e), 'danger');
      }
    }
    enviando = false;
  }
</script>

<Modal titulo="Disolver {nombre}" oncerrar={cerrarModal} testid="modal-disolver" ancho="md">
  <p class="text-sm text-secundario">
    Sus {cuadrilla?.miembros.length ?? 0} integrantes quedan sin cuadrilla ("Sin asignar · en PM") y siguen en la lista. Queda en la bitácora con hora y perfil.
  </p>
  {#if aviso}
    <div class="mt-4 p-3 rounded-lg text-sm bg-alerta-fondo text-alerta-texto border-2 border-alerta space-y-1" role="alert" data-testid="aviso-d59">
      <p class="font-bold">Está desplegada desde las {horaServidor(aviso.desplegada_desde)}{aviso.tarea ? ` (${aviso.tarea})` : ''}. Al disolverla se repliega a esta hora (D59).</p>
      <p>Integrantes: {aviso.integrantes.map((i) => i.nombre).join(', ') || 'ninguno'}.</p>
      <p>Zona aproximada: {aviso.zona_aproximada ? textoUtm(aviso.zona_aproximada.utm) : 'sin posiciones'}.</p>
    </div>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    {#if aviso}
      <button type="button" class="btn-base btn-primario" disabled={enviando} onclick={() => disolver(true)} data-testid="disolver-confirmar-d59">Replegar y disolver</button>
    {:else}
      <button type="button" class="btn-base btn-primario" disabled={enviando} onclick={() => disolver(false)} data-testid="disolver-confirmar">Disolver cuadrilla</button>
    {/if}
  {/snippet}
</Modal>
