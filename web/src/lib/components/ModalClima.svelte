<script lang="ts">
  // Registro manual de condiciones meteorológicas (A15, SW-UI-11, D35).
  // Queda en la bitácora con hora de lectura y perfil (X-Perfil).
  import { operar, textoError } from '../acciones';
  import { horaServidor } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { reloj, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { climaActual } from '../vista';
  import Modal from './Modal.svelte';

  const actual = climaActual(servidor.entidades);
  const DIRECCIONES = ['', 'N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'];

  function hhmmActual(): string {
    const d = new Date(reloj.ahora || Date.now());
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  }

  let temp = $state(actual?.temp_c != null ? String(actual.temp_c) : '');
  let humedad = $state(actual?.humedad_pct != null ? String(actual.humedad_pct) : '');
  let viento = $state(actual?.viento_kmh != null ? String(actual.viento_kmh) : '');
  let vientoDir = $state(actual?.viento_dir ?? '');
  let horaLectura = $state(actual ? horaServidor(actual.ts_lectura) : hhmmActual());
  let observacion = $state(actual?.observacion ?? '');
  let enviando = $state(false);

  const hayAlgo = $derived(
    String(temp ?? '').trim() !== '' ||
      String(humedad ?? '').trim() !== '' ||
      String(viento ?? '').trim() !== '' ||
      vientoDir.trim() !== '' ||
      observacion.trim() !== '',
  );

  function construirIsoLectura(hhmm: string): string | null {
    const m = /^(\d{1,2}):(\d{2})$/.exec(hhmm.trim());
    if (!m) return null;
    const h = Number(m[1]);
    const min = Number(m[2]);
    if (h < 0 || h > 23 || min < 0 || min > 59) return null;
    const base = new Date(reloj.ahora || Date.now());
    base.setHours(h, min, 0, 0);
    const off = -base.getTimezoneOffset();
    const signo = off >= 0 ? '+' : '-';
    const oh = String(Math.floor(Math.abs(off) / 60)).padStart(2, '0');
    const om = String(Math.abs(off) % 60).padStart(2, '0');
    const pad = (n: number) => String(n).padStart(2, '0');
    return `${base.getFullYear()}-${pad(base.getMonth() + 1)}-${pad(base.getDate())}T${pad(h)}:${pad(min)}:00.000${signo}${oh}:${om}`;
  }

  async function guardar(): Promise<void> {
    if (!hayAlgo || enviando) return;
    const tsLectura = construirIsoLectura(horaLectura);
    if (!tsLectura) {
      avisar('Ingresa la hora de lectura como HH:MM (ej. 14:30).', 'warn');
      return;
    }
    enviando = true;
    try {
      await operar('PUT', '/api/clima', {
        temp_c: String(temp ?? '').trim() === '' ? null : Number(temp),
        humedad_pct: String(humedad ?? '').trim() === '' ? null : Number(humedad),
        viento_kmh: String(viento ?? '').trim() === '' ? null : Number(viento),
        viento_dir: vientoDir || null,
        observacion: observacion.trim() || null,
        ts_lectura: tsLectura,
      });
      avisar('Condiciones meteorológicas actualizadas en bitácora.', 'ok');
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }
</script>

<Modal titulo="Condiciones Meteorológicas (PM)" oncerrar={cerrarModal} testid="modal-clima">
  <p class="text-sm text-secundario mb-4">
    Registra la lectura de la estación portátil del puesto de mando (SW-UI-11, A15). Queda en la bitácora con hora y perfil.
  </p>

  <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-temp">Temperatura (°C)</label>
      <input id="clima-temp" type="number" step="0.1" class="campo" bind:value={temp} placeholder="Ej. 28.5" data-testid="clima-temp" />
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-humedad">Humedad relativa (%)</label>
      <input
        id="clima-humedad"
        type="number"
        min="0"
        max="100"
        step="1"
        class="campo"
        bind:value={humedad}
        placeholder="Ej. 24"
        data-testid="clima-humedad"
      />
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-viento">Viento (km/h)</label>
      <input
        id="clima-viento"
        type="number"
        min="0"
        step="0.5"
        class="campo"
        bind:value={viento}
        placeholder="Ej. 18"
        data-testid="clima-viento"
      />
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-dir">Dirección del viento</label>
      <select id="clima-dir" class="campo" bind:value={vientoDir} data-testid="clima-dir">
        <option value="">Sin especificar</option>
        {#each DIRECCIONES.slice(1) as d (d)}
          <option value={d}>{d}</option>
        {/each}
      </select>
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-hora">Hora de lectura (HH:MM)</label>
      <input id="clima-hora" type="text" class="campo" bind:value={horaLectura} placeholder="14:30" data-testid="clima-hora" />
    </div>
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="clima-obs">Observación (opcional)</label>
      <input
        id="clima-obs"
        type="text"
        class="campo"
        bind:value={observacion}
        placeholder="Ej. Estación portátil PM"
        data-testid="clima-obs"
      />
    </div>
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    <button type="button" class="btn-base btn-primario" disabled={!hayAlgo || enviando} onclick={guardar} data-testid="guardar-clima">
      {enviando ? 'Guardando…' : 'Guardar lectura'}
    </button>
  {/snippet}
</Modal>
