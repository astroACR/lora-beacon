<script lang="ts">
  // Sección 5 ("El software"): detecta si el servidor local en http://localhost:8000 está arriba.
  // Si responde, embebe la interfaz real en un iframe (con opción a pantalla completa o nueva pestaña);
  // si no responde, muestra al instante la réplica animada AdelantoCI como respaldo.
  import { onMount } from 'svelte';
  import AdelantoCI from '../../lib/AdelantoCI.svelte';
  import { URL_INTERFAZ } from '../../lib/secciones';

  let { pantallaCompleta = $bindable(false) }: { pantallaCompleta?: boolean } = $props();

  type EstadoServidor = 'comprobando' | 'en_linea' | 'fuera';
  let estado = $state<EstadoServidor>('comprobando');
  let forzarReplica = $state(false);
  let anchoReplica = $state(0);

  const escala = $derived(anchoReplica > 0 ? anchoReplica / 1280 : 0.6);
  const mostrandoVivo = $derived(estado === 'en_linea' && !forzarReplica);

  async function comprobar() {
    estado = 'comprobando';
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => ctrl.abort(), 1400);
    try {
      await fetch(`${URL_INTERFAZ}/api/salud`, { mode: 'no-cors', cache: 'no-store', signal: ctrl.signal });
      estado = 'en_linea';
    } catch {
      estado = 'fuera';
    } finally {
      clearTimeout(timer);
    }
  }

  onMount(() => {
    comprobar();
  });
</script>

<div class="escena-software">
  <div class="barra-estado">
    <div class="indicador">
      <span class="punto" class:ok={estado === 'en_linea'} class:espera={estado === 'comprobando'}></span>
      {#if estado === 'en_linea'}
        <span>Servidor local en línea ({URL_INTERFAZ.replace('http://', '')})</span>
      {:else if estado === 'comprobando'}
        <span>Buscando servidor local en {URL_INTERFAZ.replace('http://', '')}…</span>
      {:else}
        <span>Mostrando respaldo animado (servidor local detenido)</span>
      {/if}
    </div>

    <div class="acciones">
      {#if estado === 'en_linea'}
        <button type="button" onclick={() => (forzarReplica = !forzarReplica)}>
          {forzarReplica ? 'Ver interfaz en vivo' : 'Ver respaldo'}
        </button>
        {#if !forzarReplica}
          <button type="button" class="primario" onclick={() => (pantallaCompleta = true)}>Pantalla completa</button>
        {/if}
      {:else}
        <button type="button" onclick={comprobar}>Reintentar conexión</button>
      {/if}
      <a class="enlace" href={URL_INTERFAZ} target="_blank" rel="noopener">Abrir en pestaña ↗</a>
    </div>
  </div>

  <div class="marco" class:marco-lleno={pantallaCompleta}>
    {#if pantallaCompleta}
      <div class="barra-full">
        <span>Interfaz real del CI · {URL_INTERFAZ.replace('http://', '')}</span>
        <button type="button" onclick={() => (pantallaCompleta = false)}>Salir de pantalla completa (Esc)</button>
      </div>
    {/if}

    {#if mostrandoVivo}
      <iframe src={URL_INTERFAZ} title="Interfaz del comandante del incidente — LoRa Beacon"></iframe>
    {:else}
      <div class="replica-caja" bind:clientWidth={anchoReplica}>
        <div class="replica-lienzo" style:transform="scale({escala})">
          <AdelantoCI />
        </div>
      </div>
    {/if}
  </div>

  <div class="pie-software">
    <div class="capacidades-chips" aria-label="Capacidades implementadas del software">
      <span>Apertura sin bloqueo · Compañía / Cuadrilla</span>
      <span>Con o sin wearable (+N · ×N)</span>
      <span>Multipantalla · App tablet offline</span>
      <span>SCI 211/204 en CSV · Plantilla .xlsx</span>
    </div>

    {#if !mostrandoVivo && estado !== 'comprobando'}
      <div class="nota-comando">
        <span>Demo real en Peñaflor:</span>
        <code>uv run --project server lora-beacon --demo --escena penaflor</code>
      </div>
    {/if}
  </div>
</div>

<style>
  .escena-software {
    display: grid;
    grid-template-rows: auto 1fr auto;
    gap: 0.7em;
    height: 100%;
    width: 100%;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .barra-estado {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.7em;
  }

  .indicador {
    display: flex;
    align-items: center;
    gap: 0.55em;
    font-size: 0.86em;
    color: var(--gris-300);
  }
  .punto {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--ambar-300);
  }
  .punto.ok {
    background: var(--verde-300);
    box-shadow: 0 0 8px rgba(111, 208, 139, 0.7);
  }
  .punto.espera {
    background: var(--azul-300);
  }

  .acciones {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5em;
  }

  button,
  .enlace {
    font: inherit;
    font-size: 0.8em;
    padding: 0.42em 0.9em;
    border-radius: 999px;
    border: 1px solid #262e3a;
    background: #0b0e14;
    color: var(--gris-300);
    text-decoration: none;
    cursor: pointer;
    transition: border-color 0.2s ease, color 0.2s ease;
  }
  button:hover,
  .enlace:hover {
    border-color: var(--azul-300);
    color: var(--gris-0);
  }
  button.primario {
    background: var(--gris-0);
    border-color: var(--gris-0);
    color: var(--gris-950);
    font-weight: 700;
  }

  .marco {
    position: relative;
    min-height: 0;
    border-radius: 12px;
    border: 1px solid #242b36;
    background: var(--color-fondo-lienzo);
    overflow: hidden;
  }
  .marco-lleno {
    position: fixed;
    inset: 0;
    z-index: 40;
    border-radius: 0;
    border: 0;
    display: grid;
    grid-template-rows: auto 1fr;
  }

  .barra-full {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.55em 1.2em;
    background: #0b0e14;
    border-bottom: 1px solid #242b36;
    color: var(--gris-300);
    font-size: 0.85em;
  }

  iframe {
    width: 100%;
    height: 100%;
    border: 0;
    display: block;
    background: var(--color-fondo-lienzo);
  }

  .replica-caja {
    width: 100%;
    height: 100%;
    overflow: hidden;
  }
  .replica-lienzo {
    width: 1280px;
    height: 800px;
    transform-origin: top left;
  }

  .pie-software {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.55em 1em;
  }
  .capacidades-chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.45em;
  }
  .capacidades-chips span {
    padding: 0.25em 0.7em;
    border-radius: 999px;
    border: 1px solid #1e242d;
    background: #0a0c10;
    color: var(--gris-300);
    font-size: 0.76em;
  }
  .nota-comando {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.55em;
    font-size: 0.76em;
    color: var(--gris-500);
    margin-left: auto;
  }
  code {
    padding: 0.2em 0.6em;
    border-radius: 5px;
    background: #0d1016;
    border: 1px solid #1e242d;
    color: var(--azul-300);
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }
</style>
