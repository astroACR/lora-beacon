<script lang="ts">
  // Pantalla de conexión inicial de la app de la tablet (D40):
  // 1. Búsqueda automática por mDNS (_lorabeacon._tcp) usando NsdManager nativo.
  // 2. Respaldo por código QR offline (getUserMedia + jsqr).
  // 3. Último recurso: dirección manual http://192.168.x.x:8000 (recordada en localStorage).
  import { onMount } from 'svelte';
  import { consultarVersionServidor, extraerUrlYToken, normalizarUrlServidor, plataforma } from '../plataforma';
  import ModalEscanerQR from './ModalEscanerQR.svelte';

  interface Props {
    mensajeInicial?: string;
    onconectado: (url: string) => void;
  }
  let { mensajeInicial = '', onconectado }: Props = $props();

  let entradaManual = $state(plataforma.urlGuardada() ?? '');
  let buscandoMdns = $state(false);
  let probandoManual = $state(false);
  let estadoMdns = $state('');
  let errorManual = $state('');
  let mostrarEscaner = $state(false);

  $effect(() => {
    if (mensajeInicial && !errorManual) {
      errorManual = mensajeInicial;
    }
  });

  async function intentarMdns(): Promise<void> {
    if (buscandoMdns) return;
    buscandoMdns = true;
    estadoMdns = 'Buscando el servidor local por WiFi (mDNS _lorabeacon._tcp)…';
    try {
      const encontrada = await plataforma.descubrirServidor(4500);
      if (encontrada) {
        estadoMdns = `Servidor encontrado en ${encontrada}. Conectando…`;
        entradaManual = encontrada;
        onconectado(encontrada);
        return;
      }
      estadoMdns = plataforma.nativa
        ? 'No se detectó un anuncio mDNS automático. Escanea el QR de la laptop o escribe la dirección.'
        : 'En el navegador de pruebas no hay mDNS nativo. Escanea el QR o escribe la dirección del servidor local.';
    } finally {
      buscandoMdns = false;
    }
  }

  async function conectarConUrl(cruda: string): Promise<void> {
    errorManual = '';
    const { origin: normalizada, token } = extraerUrlYToken(cruda);
    if (!normalizada) {
      errorManual = 'Ingresa una dirección válida, por ejemplo http://192.168.1.10:8000.';
      return;
    }
    probandoManual = true;
    try {
      await consultarVersionServidor(normalizada, 4500);
      if (token) plataforma.fijarTokenPm(token);
      plataforma.fijarUrlServidor(normalizada);
      onconectado(normalizada);
    } catch {
      errorManual = `No se pudo conectar con ${normalizada}. Verifica que la tablet esté en el mismo WiFi que la laptop y que el servidor corra con --lan.`;
    } finally {
      probandoManual = false;
    }
  }

  function enviarFormulario(e: SubmitEvent): void {
    e.preventDefault();
    void conectarConUrl(entradaManual);
  }

  function alDetectarQr(urlDetectada: string): void {
    mostrarEscaner = false;
    entradaManual = normalizarUrlServidor(urlDetectada) ?? urlDetectada;
    void conectarConUrl(urlDetectada);
  }

  onMount(() => {
    if (plataforma.nativa) {
      void intentarMdns();
    } else {
      estadoMdns = 'Modo tablet activo. Escanea el código QR o escribe la dirección del servidor local.';
    }
  });
</script>

<div class="min-h-screen flex flex-col bg-lienzo" data-testid="pantalla-conexion-tablet">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <main class="flex-1 flex items-center justify-center p-4">
    <section class="w-full max-w-xl bg-superficie border border-suave rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
      <div class="space-y-1.5">
        <span class="inline-block px-2.5 py-0.5 rounded text-xs font-bold uppercase tracking-wider bg-superficie-alt text-secundario">
          App Tablet Android · Red WiFi local
        </span>
        <h1 class="text-2xl sm:text-3xl font-bold text-primario">Conectar con la laptop del PM</h1>
        <p class="text-sm text-secundario">
          La tablet se conecta directamente al servidor local por WiFi, sin internet ni datos móviles.
        </p>
      </div>

      <!-- 1. Descubrimiento automático mDNS -->
      <div class="p-4 rounded-xl bg-superficie-alt border border-suave space-y-3" data-testid="tablet-bloque-mdns">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-xs font-bold uppercase tracking-wider text-secundario">1. Búsqueda automática (mDNS)</span>
          <span class="text-xs font-semibold {buscandoMdns ? 'text-accion' : 'text-secundario'}">
            {buscandoMdns ? 'Buscando…' : '_lorabeacon._tcp'}
          </span>
        </div>
        <p class="text-xs text-primario">{estadoMdns}</p>
        <button
          type="button"
          class="btn-base btn-secundario text-sm w-full"
          onclick={intentarMdns}
          disabled={buscandoMdns || probandoManual}
          data-testid="tablet-buscar-mdns"
        >
          {buscandoMdns ? 'Buscando servidor en la red local…' : 'Buscar servidor automáticamente'}
        </button>
      </div>

      <!-- 2. Respaldo por código QR offline -->
      <div class="space-y-2">
        <div class="text-xs font-bold uppercase tracking-wider text-secundario">2. Respaldo por código QR (sin internet)</div>
        <button
          type="button"
          class="btn-base btn-primario w-full"
          onclick={() => (mostrarEscaner = true)}
          disabled={probandoManual}
          data-testid="tablet-escanear-qr"
        >
          Escanear código QR de la laptop
        </button>
      </div>

      <!-- 3. Dirección manual -->
      <form class="space-y-2.5 pt-2 border-t border-suave" onsubmit={enviarFormulario} data-testid="tablet-form-manual">
        <label class="block text-xs font-bold uppercase tracking-wider text-secundario" for="tablet-url-manual">
          3. Dirección manual (último recurso)
        </label>
        <div class="flex flex-col sm:flex-row gap-2">
          <input
            id="tablet-url-manual"
            type="text"
            class="campo flex-1 font-mono"
            placeholder="http://192.168.1.10:8000"
            bind:value={entradaManual}
            autocomplete="off"
            autocapitalize="off"
            spellcheck="false"
            disabled={probandoManual}
            data-testid="tablet-url-input"
          />
          <button
            type="submit"
            class="btn-base btn-secundario shrink-0"
            disabled={probandoManual || !entradaManual.trim()}
            data-testid="tablet-conectar-manual"
          >
            {probandoManual ? 'Conectando…' : 'Conectar'}
          </button>
        </div>
        {#if errorManual}
          <p class="text-xs font-semibold text-alerta-texto bg-alerta-fondo border border-alerta rounded-lg px-3 py-2" data-testid="tablet-error-conexion">
            {errorManual}
          </p>
        {/if}
      </form>
    </section>
  </main>
</div>

{#if mostrarEscaner}
  <ModalEscanerQR ondetectar={alDetectarQr} oncerrar={() => (mostrarEscaner = false)} />
{/if}
