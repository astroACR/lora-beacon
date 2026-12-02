<script lang="ts">
  // "Quitar": desenlazar un equipo (D63, D68). Es la única acción que saca a una persona de la lista,
  // así que exige un motivo y, si está en una cuadrilla desplegada o SIN REPORTE, el servidor avisa
  // primero (cuadrilla, desde cuándo, estado, último contacto y última posición) y solo desenlaza con
  // la confirmación. Con un mayday sin cerrar de ese equipo, no se desenlaza.
  import { ErrorApi, operar, textoError } from '../acciones';
  import type { Bombero, MotivoDesenlace, Posicion } from '../api/tipos';
  import { horaServidor, textoUtm } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos } from '../vista';
  import Modal from './Modal.svelte';

  interface Props {
    dispositivo_id: string;
  }
  let { dispositivo_id }: Props = $props();

  interface Aviso {
    condiciones: string[];
    nombre: string;
    estado: string;
    cuadrilla: string | null;
    desplegado_desde: string | null;
    ultimo_contacto: string | null;
    posicion: Posicion | null;
  }

  const MOTIVOS: { id: MotivoDesenlace; texto: string }[] = [
    { id: 'sale_del_incidente', texto: 'El bombero sale del incidente' },
    { id: 'error_de_enlace', texto: 'Error de enlace (equipo o persona equivocada)' },
  ];

  const bombero = $derived<Bombero | undefined>(bomberos(servidor.entidades).find((b) => b.dispositivo_id === dispositivo_id));
  // svelte-ignore state_referenced_locally
  const nombre = bombero?.nombre ?? dispositivo_id; // se fija al abrir: al desenlazar, la fila desaparece
  let motivo = $state<MotivoDesenlace | ''>('');
  let detalle = $state('');
  let aviso = $state<Aviso | null>(null);
  let bloqueo = $state<string | null>(null);
  let enviando = $state(false);
  const puede = $derived(motivo !== '' && !enviando && bloqueo === null);

  async function quitar(confirmar: boolean): Promise<void> {
    if (!puede) return;
    enviando = true;
    try {
      await operar('POST', `/api/enlaces/${encodeURIComponent(dispositivo_id)}/desenlazar`, {
        motivo,
        detalle: detalle.trim() || null,
        confirmar,
      });
      avisar(`${nombre} (${dispositivo_id}) salió de la lista: queda en la bitácora.`, 'ok');
      cerrarModal();
      return;
    } catch (e) {
      if (e instanceof ErrorApi && e.codigo === 'confirmar_desenlace') aviso = e.detalle.aviso as Aviso;
      else if (e instanceof ErrorApi && e.codigo === 'mayday_abierto')
        bloqueo = `${dispositivo_id} tiene un mayday sin cerrar: ciérralo con "Emergencia superada" antes de quitarlo (D63).`;
      else avisar(textoError(e), 'danger');
    }
    enviando = false;
  }
</script>

<Modal titulo="Quitar a {nombre} ({dispositivo_id})" oncerrar={cerrarModal} testid="modal-quitar">
  <p class="text-sm text-secundario mb-4">
    Sale de la lista y de su cuadrilla a esta hora. Para pasarle otro equipo a la misma persona usa "Cambiar equipo": conserva su cuadrilla y su tiempo
    desplegado.
  </p>

  <fieldset class="space-y-2">
    <legend class="text-xs font-bold uppercase tracking-wider text-secundario mb-2">Motivo (obligatorio):</legend>
    {#each MOTIVOS as m (m.id)}
      <label class="flex items-center gap-3 p-3 min-h-[48px] rounded-xl border cursor-pointer {motivo === m.id ? 'border-fuerte bg-superficie-alt' : 'border-suave'}">
        <input type="radio" name="motivo-desenlace" value={m.id} bind:group={motivo} class="w-5 h-5 accent-accion" data-testid="motivo-{m.id}" />
        <span class="text-sm font-semibold text-primario">{m.texto}</span>
      </label>
    {/each}
    <input type="text" class="campo mt-2" placeholder="Detalle (opcional)" bind:value={detalle} aria-label="Detalle del motivo" />
  </fieldset>

  {#if bloqueo}
    <div class="mt-4 p-3 rounded-lg text-sm font-bold bg-mayday-fondo text-mayday-texto border-2 border-mayday" role="alert" data-testid="quitar-bloqueado">{bloqueo}</div>
  {:else if aviso}
    <div class="mt-4 p-3 rounded-lg text-sm bg-alerta-fondo text-alerta-texto border-2 border-alerta space-y-1" role="alert" data-testid="aviso-quitar">
      <p class="font-bold">Confirma que {aviso.nombre} ya no está en la zona:</p>
      {#if aviso.condiciones.includes('cuadrilla_desplegada')}
        <p>Está en la cuadrilla {aviso.cuadrilla ?? ''}, desplegada desde las {horaServidor(aviso.desplegado_desde)}.</p>
      {/if}
      {#if aviso.condiciones.includes('sin_reporte')}
        <p>Está SIN REPORTE (último contacto {horaServidor(aviso.ultimo_contacto)}).</p>
      {/if}
      <p>Última posición: {aviso.posicion ? textoUtm(aviso.posicion.utm) : 'sin posición'}.</p>
    </div>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    {#if aviso}
      <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={() => quitar(true)} data-testid="confirmar-quitar">Confirmar: sale de la lista</button>
    {:else}
      <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={() => quitar(false)} data-testid="quitar-confirmar">Quitar</button>
    {/if}
  {/snippet}
</Modal>
