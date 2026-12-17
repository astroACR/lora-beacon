<script lang="ts">
  // Lector de códigos QR 100 % offline para la tablet (D40, SIS-INT-01):
  // usa la cámara del dispositivo vía getUserMedia y decodifica cuadros localmente con jsqr,
  // sin descargas de modelos ML ni llamadas externas.
  import jsQR from 'jsqr';
  import { onDestroy, onMount } from 'svelte';
  import { extraerUrlYToken } from '../plataforma';
  import Modal from './Modal.svelte';

  interface Props {
    ondetectar: (url: string) => void;
    oncerrar: () => void;
  }
  let { ondetectar, oncerrar }: Props = $props();

  let videoEl = $state<HTMLVideoElement | null>(null);
  let canvasEl = $state<HTMLCanvasElement | null>(null);
  let estado = $state<'iniciando' | 'escaneando' | 'error'>('iniciando');
  let mensajeError = $state('');
  let avisoLectura = $state('');

  let stream: MediaStream | null = null;
  let rafId = 0;
  let activo = true;
  let ultimoEscaneoMs = 0;
  const INTERVALO_QR_MS = 100; // ~10 fps para reducir consumo térmico/CPU en tablet Android

  function detenerCamara(): void {
    activo = false;
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    if (stream) {
      for (const pista of stream.getTracks()) pista.stop();
      stream = null;
    }
  }

  function escanearCuadro(): void {
    if (!activo) return;
    const ahora = performance.now();
    if (ahora - ultimoEscaneoMs >= INTERVALO_QR_MS) {
      ultimoEscaneoMs = ahora;
      const video = videoEl;
      const canvas = canvasEl;
      if (video && canvas && video.readyState >= HTMLMediaElement.HAVE_ENOUGH_DATA && video.videoWidth > 0) {
        const ancho = video.videoWidth;
        const alto = video.videoHeight;
        if (canvas.width !== ancho || canvas.height !== alto) {
          canvas.width = ancho;
          canvas.height = alto;
        }
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        if (ctx) {
          ctx.drawImage(video, 0, 0, ancho, alto);
          const imagen = ctx.getImageData(0, 0, ancho, alto);
          const qr = jsQR(imagen.data, ancho, alto, { inversionAttempts: 'dontInvert' });
          if (qr?.data) {
            const { origin } = extraerUrlYToken(qr.data);
            if (origin) {
              detenerCamara();
              ondetectar(qr.data.trim());
              return;
            }
            avisoLectura = 'El código QR leído no contiene una dirección HTTP del servidor.';
          }
        }
      }
    }
    rafId = requestAnimationFrame(escanearCuadro);
  }

  onMount(async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      estado = 'error';
      mensajeError = 'Esta tablet no expone cámara al navegador. Ingresa la dirección manualmente.';
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      if (!activo) {
        detenerCamara();
        return;
      }
      if (videoEl) {
        videoEl.srcObject = stream;
        await videoEl.play();
      }
      estado = 'escaneando';
      rafId = requestAnimationFrame(escanearCuadro);
    } catch {
      estado = 'error';
      mensajeError = 'No se pudo abrir la cámara (permiso denegado o sin cámara disponible). Usa el ingreso manual.';
    }
  });

  onDestroy(() => {
    detenerCamara();
  });

  function cerrar(): void {
    detenerCamara();
    oncerrar();
  }
</script>

<Modal titulo="Escanear código QR del servidor" oncerrar={cerrar} testid="modal-escaner-qr" ancho="md">
  <div class="space-y-3">
    <p class="text-xs text-secundario">
      Apunta la cámara de la tablet al código QR que muestra la laptop del Puesto de Mando en la Vista Técnica RF.
    </p>

    {#if estado === 'error'}
      <div class="p-4 rounded-xl bg-alerta-fondo border border-alerta text-sm text-alerta-texto" data-testid="qr-error-camara">
        {mensajeError}
      </div>
    {:else}
      <div class="relative rounded-xl overflow-hidden border border-suave bg-gris-950 aspect-[4/3] flex items-center justify-center">
        <!-- svelte-ignore a11y_media_has_caption -->
        <video bind:this={videoEl} class="w-full h-full object-cover" autoplay playsinline muted></video>
        {#if estado === 'iniciando'}
          <span class="absolute text-xs font-semibold text-gris-0 bg-gris-950/75 px-3 py-1.5 rounded-lg">
            Iniciando cámara…
          </span>
        {:else}
          <div class="pointer-events-none absolute inset-6 border-2 border-ok rounded-xl"></div>
        {/if}
      </div>
      <canvas bind:this={canvasEl} class="hidden"></canvas>
      {#if avisoLectura}
        <p class="text-xs font-semibold text-alerta-texto">{avisoLectura}</p>
      {/if}
    {/if}
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrar} data-testid="qr-cerrar">
      Cancelar
    </button>
  {/snippet}
</Modal>
