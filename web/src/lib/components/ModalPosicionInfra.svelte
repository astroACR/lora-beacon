<script lang="ts">
  // Posición manual de un repetidor u otro nodo de infraestructura (D46, A17).
  import { operar, textoError } from '../acciones';
  import type { Nodo } from '../api/tipos';
  import { textoUtm } from '../formato';
  import { aUtm } from '../map/utm';
  import { cerrarModal, pedirPuntoEnMapa } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import Modal from './Modal.svelte';

  interface Props {
    dispositivo_id: string;
    lat?: number;
    lon?: number;
  }
  let { dispositivo_id, lat, lon }: Props = $props();

  const zona = servidor.parametros?.zona_utm ?? 19;
  const hem = servidor.parametros?.hemisferio ?? 'S';
  const nodo = $derived(servidor.entidades[`infra:${dispositivo_id}`] as Nodo | undefined);
  const puedeElegirMapa = $derived(sesion.pantalla === 'operativa');

  function iniciales(): { este: string; norte: string } {
    if (lat !== undefined && lon !== undefined) {
      const [e, n] = aUtm(lat, lon, zona, hem);
      return { este: String(Math.round(e)), norte: String(Math.round(n)) };
    }
    const u = nodo?.posicion?.utm;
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
      await operar('PUT', `/api/infra/${encodeURIComponent(dispositivo_id)}/posicion`, {
        modo: 'manual',
        este: Number(este),
        norte: Number(norte),
        zona,
        hemisferio: hem,
      });
      avisar(`Posición manual de ${dispositivo_id} guardada en bitácora.`, 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }

  async function usarGnss(): Promise<void> {
    if (enviando) return;
    enviando = true;
    try {
      await operar('PUT', `/api/infra/${encodeURIComponent(dispositivo_id)}/posicion`, { modo: 'gnss' });
      avisar(`${dispositivo_id} vuelve a usar el GNSS del nodo.`, 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }
</script>

<Modal titulo="Posición de {dispositivo_id}" oncerrar={cerrarModal} testid="modal-infra-pos">
  <div class="space-y-3 text-sm">
    <div class="p-3 rounded-xl bg-superficie-alt border border-suave text-xs space-y-1">
      <div>
        Fuente actual:
        <strong class="text-primario">
          {nodo?.posicion_fuente === 'manual' ? 'Manual (D46)' : nodo?.posicion_fuente === 'gnss' ? 'GNSS del nodo' : 'Sin posición'}
        </strong>
      </div>
      {#if nodo?.posicion}
        <div>Posición mostrada: <strong class="text-primario">{textoUtm(nodo.posicion.utm)}</strong></div>
      {/if}
      {#if nodo?.posicion_gnss}
        <div>GNSS del nodo: <strong class="text-primario">{textoUtm(nodo.posicion_gnss.utm)}</strong></div>
      {/if}
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="infra-este">UTM Este (m) · Zona {zona}{hem}</label>
        <input id="infra-este" type="number" step="1" class="campo" bind:value={este} placeholder="Ej. 326500" data-testid="infra-este" />
      </div>
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="infra-norte">UTM Norte (m) · Zona {zona}{hem}</label>
        <input id="infra-norte" type="number" step="1" class="campo" bind:value={norte} placeholder="Ej. 6286100" data-testid="infra-norte" />
      </div>
    </div>

    {#if puedeElegirMapa}
      <button
        type="button"
        class="btn-base btn-secundario w-full text-sm"
        onclick={() => pedirPuntoEnMapa({ tipo: 'infra_pos', dispositivo_id })}
        data-testid="infra-marcar-mapa"
      >
        Marcar punto en el mapa
      </button>
    {/if}
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    {#if nodo?.posicion_fuente === 'manual'}
      <button type="button" class="btn-base btn-secundario" disabled={enviando} onclick={usarGnss} data-testid="infra-volver-gnss">
        Usar GNSS del nodo
      </button>
    {/if}
    <button type="button" class="btn-base btn-primario" disabled={!esValido || enviando} onclick={guardarManual} data-testid="infra-guardar">
      {enviando ? 'Guardando…' : 'Guardar posición'}
    </button>
  {/snippet}
</Modal>
