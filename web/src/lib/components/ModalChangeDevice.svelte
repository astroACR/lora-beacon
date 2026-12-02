<script lang="ts">
  // "Cambiar equipo" (D63): el mismo bombero sigue con otro wearable y conserva su cuadrilla, su rol
  // de líder y su tiempo desplegado. Con un mayday sin cerrar del equipo actual no se cambia (D68).
  // Los avisos del equipo nuevo (batería, reporte, clave) no bloquean (D32).
  import { ErrorApi, operar, textoError } from '../acciones';
  import type { AvisoEnlace, Bombero } from '../api/tipos';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos } from '../vista';
  import Modal from './Modal.svelte';

  interface Props {
    dispositivo_id: string;
  }
  let { dispositivo_id }: Props = $props();

  const AVISO: Record<AvisoEnlace, string> = {
    sin_reporte: 'sin reporte',
    bateria_baja: 'batería baja',
    sin_clave_gateway: 'sin clave del gateway',
    clave_gateway_sin_informar: 'clave del gateway sin informar',
  };

  const bombero = $derived<Bombero | undefined>(bomberos(servidor.entidades).find((b) => b.dispositivo_id === dispositivo_id));
  // svelte-ignore state_referenced_locally
  const nombre = bombero?.nombre ?? dispositivo_id;
  let nuevo = $state('');
  let detalle = $state('');
  let error = $state<string | null>(null);
  let enviando = $state(false);
  const codigo = $derived(nuevo.trim().toUpperCase());
  const puede = $derived(codigo !== '' && codigo !== dispositivo_id && !enviando);

  async function cambiar(): Promise<void> {
    if (!puede) return;
    enviando = true;
    error = null;
    try {
      const r = await operar<{ avisos: AvisoEnlace[] }>('POST', `/api/enlaces/${encodeURIComponent(dispositivo_id)}/cambiar`, {
        nuevo_dispositivo_id: codigo,
        detalle: detalle.trim() || null,
      });
      if (r.avisos.length) avisar(`${nombre} ahora usa ${codigo}. Revisa: ${r.avisos.map((a) => AVISO[a]).join(', ')}.`, 'warn');
      else avisar(`${nombre} ahora usa ${codigo}: batería y clave OK.`, 'ok');
      cerrarModal();
      return;
    } catch (e) {
      error =
        e instanceof ErrorApi && e.codigo === 'equipo_desconocido'
          ? `El equipo ${codigo} no está registrado. Revisa la etiqueta impresa en la carcasa.`
          : textoError(e);
    }
    enviando = false;
  }
</script>

<Modal titulo="Cambiar equipo de {nombre}" oncerrar={cerrarModal} testid="modal-cambiar-equipo" ancho="md">
  <p class="text-sm text-secundario mb-4">
    Equipo actual: <strong class="font-mono text-primario">{dispositivo_id}</strong>. Conserva su cuadrilla, su rol de líder y su tiempo desplegado (D63).
  </p>
  <form
    class="space-y-3"
    onsubmit={(e) => {
      e.preventDefault();
      void cambiar();
    }}
  >
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="cambio-codigo">Código del equipo nuevo</label>
      <input id="cambio-codigo" type="text" class="campo font-mono" placeholder="Ej. LB-22" bind:value={nuevo} autocomplete="off" data-testid="cambio-codigo" />
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="cambio-detalle">Motivo (opcional)</label>
      <input id="cambio-detalle" type="text" class="campo" placeholder="Ej. batería agotada" bind:value={detalle} autocomplete="off" />
    </div>
  </form>
  {#if error}
    <div class="mt-3 p-3 rounded-lg text-sm font-semibold bg-alerta-fondo text-alerta-texto border border-alerta" role="alert" data-testid="cambio-error">{error}</div>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={cambiar} data-testid="cambio-confirmar">Cambiar equipo</button>
  {/snippet}
</Modal>
