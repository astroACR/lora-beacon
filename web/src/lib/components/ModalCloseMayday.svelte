<script lang="ts">
  // Cierre obligatorio del mayday (D31, SIS-CON-11): "Emergencia superada" solo se habilita después
  // de elegir "Confirmado por"; "Otro" exige texto. Reconocer o la cancelación del bombero no lo
  // cierran. Sirve desde activa, reconocida o cancelada por el bombero (A7). El servidor registra
  // hora, perfil y vía (bitácora).
  import { operar, textoError } from '../acciones';
  import type { Alarma, ConfirmadoPor } from '../api/tipos';
  import { horaServidor } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import Modal from './Modal.svelte';

  interface Props {
    alarma_id: number;
  }
  let { alarma_id }: Props = $props();

  // Textos de la maqueta.
  const OPCIONES: { id: ConfirmadoPor; texto: string }[] = [
    { id: 'radiofrecuencia', texto: 'Radiofrecuencia (contacto radial directo)' },
    { id: 'visual', texto: 'Visual (contacto visual en terreno / PM)' },
    { id: 'companero', texto: 'Por compañero / líder de cuadrilla' },
    { id: 'otro', texto: 'Otro (especificar)' },
  ];

  const alarma = $derived(servidor.entidades[`alarma:${alarma_id}`] as Alarma | undefined);
  let via = $state<ConfirmadoPor | ''>('');
  let texto = $state('');
  let enviando = $state(false);
  const puede = $derived(via !== '' && (via !== 'otro' || texto.trim() !== '') && !enviando);

  const quien = $derived.by(() => {
    const a = alarma;
    if (!a) return '';
    if (a.nombre) return a.nombre;
    if (a.dispositivo_id === null) return `Equipo no identificado · ${a.node_id_texto}`;
    return a.ultimo_usuario ? `${a.dispositivo_id} (último usuario: ${a.ultimo_usuario})` : a.dispositivo_id;
  });
  const estado = $derived(
    alarma?.estado === 'cancelada' ? 'Cancelado por bombero' : alarma?.estado === 'reconocida' ? 'Reconocido' : 'Activo, sin reconocer',
  );

  // Si otro operador lo cierra mientras este modal está abierto, se avisa y se cierra.
  $effect(() => {
    if (!alarma && !enviando) {
      avisar('Ese mayday ya fue cerrado por otro operador.', 'info');
      cerrarModal();
    }
  });

  async function cerrar(): Promise<void> {
    if (!puede) return;
    enviando = true;
    try {
      await operar('POST', `/api/alarmas/${alarma_id}/cerrar`, {
        confirmado_por: via,
        confirmado_texto: via === 'otro' ? texto.trim() : null,
      });
      avisar('Mayday cerrado y registrado en bitácora SCI.', 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }
</script>

{#if alarma}
  <Modal titulo="Cerrar Alarma de Mayday" oncerrar={cerrarModal} testid="modal-cerrar-mayday">
    <p class="text-sm text-secundario mb-4">
      Bombero: <strong class="text-primario">{quien}</strong> ({estado}, activado {horaServidor(alarma.ts_inicio)}). Reconocer o cancelar no cierra la
      emergencia: selecciona obligatoriamente la vía de confirmación (SIS-CON-11).
    </p>

    <fieldset class="space-y-2">
      <legend class="text-xs font-bold uppercase tracking-wider text-secundario mb-2">Confirmado por (obligatorio):</legend>
      {#each OPCIONES as o (o.id)}
        <label class="flex items-center gap-3 p-3 min-h-[48px] rounded-xl border cursor-pointer {via === o.id ? 'border-fuerte bg-superficie-alt' : 'border-suave'}">
          <input type="radio" name="confirmado-por" value={o.id} bind:group={via} class="w-5 h-5 accent-accion" data-testid="confirmado-{o.id}" />
          <span class="text-sm font-semibold text-primario">{o.texto}</span>
        </label>
      {/each}
      {#if via === 'otro'}
        <input
          type="text"
          class="campo mt-2"
          placeholder="Describe cómo se confirmó la integridad del bombero..."
          bind:value={texto}
          aria-label="Cómo se confirmó"
          data-testid="confirmado-texto"
        />
      {/if}
    </fieldset>

    {#snippet pie()}
      <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
      <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={cerrar} data-testid="emergencia-superada">Emergencia superada</button>
    {/snippet}
  </Modal>
{/if}
