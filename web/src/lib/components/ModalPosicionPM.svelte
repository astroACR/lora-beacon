<script lang="ts">
  // Diálogo único para editar la posición del Puesto de Mando (D76, D86, Q11).
  // * Por defecto sigue el GNSS del gateway.
  // * La corrección manual prevalece sobre el GNSS hasta que se elija volver al gateway.
  // * Incluye botón de interacción "Marcar en el mapa" cuando se opera sobre el mapa (Q11).
  import { operar, textoError } from '../acciones';
  import { textoUtm } from '../formato';
  import { aUtm } from '../map/utm';
  import { cerrarModal, pedirPuntoEnMapa } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { gateway, pmActual } from '../vista';
  import Modal from './Modal.svelte';

  interface Props {
    lat?: number;
    lon?: number;
  }
  let { lat, lon }: Props = $props();

  const zona = servidor.parametros?.zona_utm ?? 19;
  const hem = servidor.parametros?.hemisferio ?? 'S';
  const pm = $derived(pmActual(servidor.entidades));
  const gw = $derived(gateway(servidor.entidades));
  const puedeElegirMapa = $derived(sesion.pantalla === 'operativa');

  function iniciales(): { este: string; norte: string } {
    if (lat !== undefined && lon !== undefined) {
      const [e, n] = aUtm(lat, lon, zona, hem);
      return { este: String(Math.round(e)), norte: String(Math.round(n)) };
    }
    const u = pm?.posicion.utm;
    return u ? { este: String(Math.round(u.este)), norte: String(Math.round(u.norte)) } : { este: '', norte: '' };
  }

  const init = iniciales();
  let este = $state(init.este);
  let norte = $state(init.norte);
  let enviando = $state(false);

  const esValido = $derived(
    String(este ?? '').trim() !== '' &&
      String(norte ?? '').trim() !== '' &&
      !Number.isNaN(Number(este)) &&
      !Number.isNaN(Number(norte)) &&
      Number(este) > 0 &&
      Number(norte) > 0,
  );

  async function guardarManual(): Promise<void> {
    if (!esValido || enviando) return;
    enviando = true;
    try {
      await operar('PUT', '/api/pm', {
        modo: 'manual',
        este: Number(este),
        norte: Number(norte),
        zona,
        hemisferio: hem,
      });
      avisar('Posición manual del Puesto de Mando guardada en bitácora.', 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }

  async function volverAGateway(): Promise<void> {
    if (enviando) return;
    enviando = true;
    try {
      await operar('PUT', '/api/pm', { modo: 'gateway' });
      avisar('El Puesto de Mando vuelve a seguir el GNSS del gateway.', 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }
</script>

<Modal titulo="Posición del Puesto de Mando (PM)" oncerrar={cerrarModal} testid="modal-pm">
  <div class="space-y-3 text-sm">
    <div class="p-3 rounded-xl bg-superficie-alt border border-suave text-xs space-y-1">
      <div>
        Fuente actual:
        <strong class="text-primario" data-testid="pm-fuente-actual">
          {#if !pm}
            Sin posición (gateway sin GNSS)
          {:else if pm.fuente === 'manual'}
            Manual (prevalece sobre el GNSS)
          {:else}
            GNSS del gateway ({pm.dispositivo_gateway ?? 'GW'})
          {/if}
        </strong>
      </div>
      {#if pm}
        <div>PM actual: <strong class="text-primario">{textoUtm(pm.posicion.utm)}</strong></div>
      {/if}
      {#if pm?.posicion_gateway}
        <div>GNSS del gateway: <strong class="text-primario">{textoUtm(pm.posicion_gateway.utm)}</strong></div>
      {:else if gw?.posicion_gnss}
        <div>GNSS del gateway: <strong class="text-primario">{textoUtm(gw.posicion_gnss.utm)}</strong></div>
      {:else}
        <div class="text-secundario">El gateway aún no informa posición GNSS (Q11: puedes fijar el PM a mano).</div>
      {/if}
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="pm-este">UTM Este (m) · Zona {zona}{hem}</label>
        <input id="pm-este" type="number" step="1" class="campo" bind:value={este} placeholder="Ej. 326400" data-testid="pm-este" />
      </div>
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="pm-norte">UTM Norte (m) · Zona {zona}{hem}</label>
        <input id="pm-norte" type="number" step="1" class="campo" bind:value={norte} placeholder="Ej. 6285950" data-testid="pm-norte" />
      </div>
    </div>

    {#if puedeElegirMapa}
      <button
        type="button"
        class="btn-base btn-secundario w-full text-sm"
        onclick={() => pedirPuntoEnMapa({ tipo: 'pm' })}
        data-testid="pm-marcar-mapa"
      >
        Marcar punto en el mapa
      </button>
    {/if}
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    {#if pm?.fuente === 'manual'}
      <button
        type="button"
        class="btn-base btn-secundario"
        disabled={enviando}
        onclick={volverAGateway}
        data-testid="pm-volver-gateway"
      >
        Volver al GNSS del gateway
      </button>
    {/if}
    <button
      type="button"
      class="btn-base btn-primario"
      disabled={!esValido || enviando}
      onclick={guardarManual}
      data-testid="pm-guardar"
    >
      {enviando ? 'Guardando…' : 'Fijar posición del PM'}
    </button>
  {/snippet}
</Modal>
