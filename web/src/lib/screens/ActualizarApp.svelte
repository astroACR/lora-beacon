<script lang="ts">
  // Pantalla bloqueante por versión de contrato B4 incompatible (D40).
  // Mientras `contrato_b4` del servidor no coincida con lo que espera la app, no se permite operar.
  import { plataforma } from '../plataforma';
  import { servidor } from '../stores/servidor.svelte';

  interface Props {
    onreintentar: () => void;
    oncambiarservidor?: () => void;
  }
  let { onreintentar, oncambiarservidor }: Props = $props();
</script>

<div class="min-h-screen flex flex-col bg-lienzo" data-testid="pantalla-actualizar-app">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <main class="flex-1 flex items-center justify-center p-4">
    <section
      class="w-full max-w-xl bg-superficie border-2 border-alerta rounded-2xl p-6 sm:p-8 shadow-sm space-y-5"
      role="alert"
    >
      <div class="space-y-2">
        <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-bold uppercase tracking-wider bg-alerta-fondo text-alerta-texto border border-alerta">
          ▲ Versión incompatible · Operación bloqueada
        </span>
        <h1 class="text-2xl sm:text-3xl font-bold text-primario">Actualiza la app de la tablet</h1>
        <p class="text-sm text-secundario">
          El servidor local del Puesto de Mando usa una versión distinta del contrato B4. Por seguridad operativa no puedes operar hasta actualizar la app.
        </p>
      </div>

      <div class="p-4 rounded-xl bg-superficie-alt border border-suave space-y-1.5 text-sm">
        <div class="flex items-center justify-between gap-3">
          <span class="text-secundario">Contrato B4 esperado por esta app:</span>
          <strong class="font-mono text-primario">v{servidor.versionEsperada}</strong>
        </div>
        <div class="flex items-center justify-between gap-3">
          <span class="text-secundario">Contrato B4 informado por el servidor:</span>
          <strong class="font-mono text-alerta-texto" data-testid="version-recibida">
            {servidor.versionRecibida === null ? 'Desconocido' : `v${servidor.versionRecibida}`}
          </strong>
        </div>
        {#if servidor.versionServidor}
          <div class="flex items-center justify-between gap-3">
            <span class="text-secundario">Versión del servidor local:</span>
            <strong class="font-mono text-primario">{servidor.versionServidor}</strong>
          </div>
        {/if}
        {#if plataforma.nombre === 'app' && plataforma.urlGuardada()}
          <div class="flex items-center justify-between gap-3">
            <span class="text-secundario">Servidor consultado:</span>
            <strong class="font-mono text-xs text-primario">{plataforma.urlGuardada()}</strong>
          </div>
        {/if}
      </div>

      <p class="text-xs text-secundario">
        Conecta la tablet por cable USB a la laptop del Puesto de Mando para instalar la APK actualizada y vuelve a abrir la aplicación.
      </p>

      <div class="flex flex-wrap items-center gap-3 pt-1">
        <button type="button" class="btn-base btn-primario" onclick={onreintentar} data-testid="actualizar-reintentar">
          Volver a comprobar
        </button>
        {#if plataforma.nombre === 'app' && oncambiarservidor}
          <button
            type="button"
            class="btn-base btn-secundario"
            onclick={oncambiarservidor}
            data-testid="actualizar-cambiar-servidor"
          >
            Cambiar servidor
          </button>
        {/if}
      </div>
    </section>
  </main>
</div>
