<script lang="ts">
  // Pantalla 5: Incidente Cerrado, Exportación CSV (SCI 211, SCI 204, registro completo y
  // despliegues; A12, A13, D58, D64) y Reproducción histórica sobre el mapa desde evento.ts_rx
  // (SW-DAT-04, A21).
  import { onDestroy, onMount } from 'svelte';
  import { obtener, urlConToken } from '../api/cliente';
  import type { RespuestaReproduccion, ResumenIncidente } from '../api/tipos';
  import AvisoModoSombra from '../components/AvisoModoSombra.svelte';
  import { duracion, horaServidor, horaServidorSeg } from '../formato';
  import Mapa, { type Marcador, type Rastro } from '../map/Mapa.svelte';
  import { aUtm } from '../map/utm';
  import { cargarMapas } from '../stores/mapas.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { cambiarTema, sesion } from '../stores/sesion.svelte';

  interface Props {
    incidenteId: number;
    oncambiarperfil: () => void;
    onnuevoincidente: () => void;
  }
  let { incidenteId, oncambiarperfil, onnuevoincidente }: Props = $props();

  let resumen = $state<ResumenIncidente | null>(null);
  let repro = $state<RespuestaReproduccion | null>(null);
  let cargando = $state(true);
  let cargandoRepro = $state(true);
  let error = $state<string | null>(null);

  let indice = $state(0);
  let reproduciendo = $state(false);
  let velocidad = $state(60); // 60x por defecto: recorre ~3 h en ~3 min
  let timer: ReturnType<typeof setInterval> | null = null;
  let enfocado = $state<string | null>(null);

  const zonaUtm = $derived(servidor.parametros?.zona_utm ?? 19);
  const hemisferio = $derived(servidor.parametros?.hemisferio ?? 'S');

  onMount(async () => {
    void cargarMapas(servidor.instancia || 'cerrado');
    const promRepro = obtener<RespuestaReproduccion>(`/api/incidentes/${incidenteId}/reproduccion`)
      .then((rep) => {
        repro = rep;
        indice = Math.max(0, rep.cuadros.length - 1);
      })
      .catch(() => {
        if (!resumen) error = 'No se pudo cargar el resumen y la reproducción del incidente cerrado.';
      })
      .finally(() => {
        cargandoRepro = false;
      });
    try {
      resumen = await obtener<ResumenIncidente>(`/api/incidentes/${incidenteId}/resumen`);
      cargando = false;
      await promRepro;
    } catch {
      error = 'No se pudo cargar el resumen y la reproducción del incidente cerrado.';
      cargando = false;
    }
  });

  onDestroy(() => {
    if (timer) clearInterval(timer);
  });

  function detener(): void {
    reproduciendo = false;
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  function alternarReproduccion(): void {
    if (!repro || repro.cuadros.length <= 1) return;
    if (reproduciendo) {
      detener();
      return;
    }
    if (indice >= repro.cuadros.length - 1) indice = 0;
    reproduciendo = true;
    timer = setInterval(() => {
      if (!repro) return;
      if (indice >= repro.cuadros.length - 1) {
        detener();
        return;
      }
      indice += 1;
    }, Math.max(80, Math.round(1000 / Math.max(1, velocidad / 15))));
  }

  const cuadro = $derived(repro && repro.cuadros.length ? repro.cuadros[Math.min(indice, repro.cuadros.length - 1)] : null);

  const transcurridoS = $derived.by(() => {
    if (!repro || !cuadro) return 0;
    return Math.max(0, Math.floor((Date.parse(cuadro.ts) - Date.parse(repro.incidente.inicio)) / 1000));
  });

  const marcadores = $derived.by((): Marcador[] => {
    if (!cuadro) return [];
    const r: Marcador[] = [];
    for (const inf of cuadro.infraestructura) {
      if (!inf.posicion) continue;
      const esGw = inf.tipo_dispositivo === 'gateway';
      const energia = inf.alimentacion_externa ? 'ext.' : inf.bat_pct === null ? '—' : `${inf.bat_pct}%`;
      r.push({
        clave: `infra:${inf.dispositivo_id}`,
        clase: esGw ? 'gateway' : 'repetidor',
        estado: inf.estado,
        etiqueta: esGw ? 'Puesto de Mando' : `${inf.dispositivo_id} (${energia})`,
        lat: inf.posicion.lat,
        lon: inf.posicion.lon,
        utm: inf.posicion.utm,
      });
    }
    for (const b of cuadro.bomberos) {
      if (!b.posicion) continue;
      r.push({
        clave: `bombero:${b.bombero_id}`,
        clase: 'bombero',
        estado: b.estado,
        etiqueta: b.nombre,
        lat: b.posicion.lat,
        lon: b.posicion.lon,
        utm: b.posicion.utm,
      });
    }
    return r;
  });

  const lineas = $derived.by((): Rastro[] => {
    if (!repro || !cuadro) return [];
    const limiteMs = Date.parse(cuadro.ts);
    const estadoDe = new Map(cuadro.bomberos.map((b) => [b.bombero_id, b.estado]));
    const r: Rastro[] = [];
    for (const [bidStr, pts] of Object.entries(repro.rastros)) {
      const bid = Number(bidStr);
      const filtrados = pts
        .filter(([ts]) => Date.parse(ts) <= limiteMs)
        .map(([ts, lat, lon]) => {
          const [e, n] = aUtm(lat, lon, zonaUtm, hemisferio);
          return { t: Date.parse(ts), lat, lon, e, n };
        });
      if (filtrados.length > 1) {
        r.push({
          clave: `bombero:${bid}`,
          // C-058: un bombero sin estado en este cuadro no se pinta como OK.
          estado: estadoDe.get(bid) ?? 'sin_dato',
          puntos: filtrados,
        });
      }
    }
    return r;
  });

  const zona = $derived.by(() => {
    const m = marcadores[0];
    return m ? `${m.utm.zona}${m.utm.letra}` : `${zonaUtm}${hemisferio}`;
  });

  function irAHito(tsIso: string): void {
    if (!repro || !repro.cuadros.length) return;
    const ms = Date.parse(tsIso);
    const idx = repro.cuadros.findIndex((c) => Date.parse(c.ts) >= ms);
    indice = idx === -1 ? repro.cuadros.length - 1 : idx;
  }

  const nombreIncidente = $derived(resumen?.incidente.nombre ?? repro?.incidente.nombre ?? `Incidente #${incidenteId}`);
  const modoSombra = $derived(resumen?.incidente.modo_sombra ?? repro?.incidente.modo_sombra ?? false);
</script>

<div class="min-h-screen flex flex-col bg-lienzo" data-testid="pantalla-cerrado">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <header class="h-[56px] bg-superficie border-b border-suave px-4 flex items-center justify-between gap-2 shrink-0">
    <div class="flex items-center gap-2.5 min-w-0">
      <span class="font-bold text-primario truncate">Incidente Cerrado · Exportación SCI y Reproducción</span>
      <span class="px-2 py-0.5 rounded text-xs font-semibold bg-superficie-alt text-secundario truncate">{nombreIncidente}</span>
      {#if modoSombra}<AvisoModoSombra />{/if}
    </div>
    <div class="flex items-center gap-2 shrink-0">
      <button
        type="button"
        title="Alternar modo claro/oscuro de alto contraste"
        class="h-9 w-9 rounded-lg border border-suave bg-superficie-alt text-primario flex items-center justify-center cursor-pointer"
        onclick={cambiarTema}
        data-testid="cambiar-tema"
      >
        {sesion.tema === 'light' ? '☾' : '☀'}
      </button>
      <button type="button" class="btn-base btn-secundario !min-h-[38px] text-xs" onclick={onnuevoincidente} data-testid="nuevo-incidente">
        ← Nuevo incidente
      </button>
      <button type="button" class="btn-base btn-primario !min-h-[38px] text-xs" onclick={oncambiarperfil} data-testid="finalizar-sesion">
        Finalizar sesión
      </button>
    </div>
  </header>

  <main class="flex-1 max-w-6xl w-full mx-auto p-4 sm:p-6 space-y-5">
    {#if cargando}
      <div class="bg-superficie border border-suave rounded-xl p-6 text-sm text-secundario">Cargando registros del incidente cerrado…</div>
    {:else if error}
      <div class="bg-superficie border border-fuerte rounded-xl p-6 text-sm font-semibold text-primario">{error}</div>
    {:else}
      <!-- Barra de Exportación CSV (A12, A13, D58, D64) -->
      <section class="bg-superficie border border-suave rounded-xl p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4" data-testid="panel-exportacion">
        <div>
          <h2 class="text-base font-bold text-primario">Exportación de Formularios SCI y Registros</h2>
          <p class="text-xs text-secundario mt-0.5">
            SCI 211 y SCI 204 en <strong>formato provisorio (referencia CONAFOR, T0.7)</strong> · UTF-8 con BOM · Coordenadas UTM WGS-84.
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <a
            href={urlConToken(`/api/export/sci211.csv?incidente_id=${incidenteId}`)}
            download="SCI_211_Control_Recursos.csv"
            class="btn-base btn-primario text-xs no-underline"
            data-testid="export-sci211"
          >
            ⬇ SCI 211 (Llegadas)
          </a>
          <a
            href={urlConToken(`/api/export/sci204.csv?incidente_id=${incidenteId}`)}
            download="SCI_204_Asignaciones_Tacticas.csv"
            class="btn-base btn-primario text-xs no-underline"
            data-testid="export-sci204"
          >
            ⬇ SCI 204 (Cuadrillas)
          </a>
          <a
            href={urlConToken(`/api/export/registro.csv?incidente_id=${incidenteId}`)}
            download="LoRa_Beacon_Registro_Completo.csv"
            class="btn-base btn-secundario text-xs no-underline"
            data-testid="export-registro"
          >
            ⬇ Registro completo (CSV)
          </a>
          <a
            href={urlConToken(`/api/export/despliegues.csv?incidente_id=${incidenteId}`)}
            download="LoRa_Beacon_Despliegues.csv"
            class="btn-base btn-secundario text-xs no-underline"
            data-testid="export-despliegues"
          >
            ⬇ Despliegues
          </a>
        </div>
      </section>

      <!-- Vista previa paralela SCI 211 y SCI 204 -->
      {#if resumen}
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div class="bg-superficie border border-suave rounded-xl p-4" data-testid="preview-sci211">
            <div class="flex items-center justify-between border-b border-suave pb-2 mb-3">
              <span class="font-bold text-sm text-primario">Vista Previa · SCI 211 (Control de Recursos)</span>
              <span class="text-xs text-secundario">Provisorio CONAFOR</span>
            </div>
            <div class="max-h-56 overflow-y-auto text-xs">
              <table class="w-full text-left border-collapse">
                <thead>
                  <tr class="bg-superficie-alt text-secundario">
                    <th class="p-2">Llegada</th>
                    <th class="p-2">Equipo(s)</th>
                    <th class="p-2">Voluntario</th>
                    <th class="p-2">Estado</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-suave">
                  {#each resumen.sci211 as f (f.bombero_id)}
                    <tr>
                      <td class="p-2 font-mono">{f.hora_llegada ? horaServidor(f.hora_llegada) : 'Sin reporte'}</td>
                      <td class="p-2 font-mono font-bold text-primario">{f.equipos}</td>
                      <td class="p-2 text-primario">{f.nombre}</td>
                      <td class="p-2 text-secundario">{f.estado}</td>
                    </tr>
                  {/each}
                </tbody>
              </table>
            </div>
          </div>

          <div class="bg-superficie border border-suave rounded-xl p-4" data-testid="preview-sci204">
            <div class="flex items-center justify-between border-b border-suave pb-2 mb-3">
              <span class="font-bold text-sm text-primario">Vista Previa · SCI 204 (Asignaciones Tácticas)</span>
              <span class="text-xs text-secundario">Provisorio CONAFOR</span>
            </div>
            <div class="max-h-56 overflow-y-auto space-y-2 text-xs">
              {#if resumen.sci204.length === 0}
                <p class="text-secundario">Sin cuadrillas registradas en este incidente.</p>
              {/if}
              {#each resumen.sci204 as c (c.cuadrilla_id)}
                <div class="p-2.5 rounded-lg bg-superficie-alt border border-suave">
                  <div class="font-bold text-primario">{c.nombre}{c.tarea ? ` · ${c.tarea}` : ''}</div>
                  <div class="text-secundario mt-0.5">
                    Líder: <strong class="text-primario">{c.lider || '—'}</strong> · Dotación:
                    <strong class="text-primario">{c.cantidad_integrantes}</strong> · Tiempo desplegado:
                    <strong class="text-primario">{c.tiempo_desplegado}</strong>
                  </div>
                </div>
              {/each}
            </div>
          </div>
        </div>
      {/if}

      <!-- Reproducción del Incidente sobre el Mapa desde evento.ts_rx (SW-DAT-04, A21) -->
      {#if cargandoRepro && !repro}
        <section class="bg-superficie border border-suave rounded-xl p-4 text-sm text-secundario" data-testid="panel-reproduccion-cargando">
          Construyendo línea de tiempo…
        </section>
      {:else if repro}
        <section class="bg-superficie border border-suave rounded-xl p-4 flex flex-col h-[480px]" data-testid="panel-reproduccion">
          <div class="flex flex-wrap items-center justify-between gap-3 mb-2">
            <div>
              <h3 class="text-sm font-bold text-primario">Reproducción Histórica del Incidente</h3>
              <p class="text-xs text-secundario">
                Línea de tiempo real desde <code>evento.ts_rx</code> ({horaServidorSeg(repro.incidente.inicio)} – {horaServidorSeg(repro.incidente.fin)}).
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="btn-base btn-primario !min-h-[44px] px-4 text-xs"
                disabled={repro.cuadros.length <= 1}
                onclick={alternarReproduccion}
                data-testid="repro-play"
              >
                {reproduciendo ? '⏸ Pausar' : '▶ Reproducir'}
              </button>
              <select
                class="h-11 px-2 rounded-lg border border-suave bg-superficie-alt text-primario text-xs font-semibold"
                bind:value={velocidad}
                aria-label="Velocidad de reproducción"
              >
                <option value={15}>15×</option>
                <option value={60}>60×</option>
                <option value={180}>180×</option>
                <option value={600}>600×</option>
              </select>
              <div class="flex items-center gap-2 w-full sm:w-72">
                <span class="text-xs font-mono font-bold text-primario tabular-nums" data-testid="repro-hora">
                  {cuadro ? horaServidorSeg(cuadro.ts) : '—'}
                </span>
                <input
                  type="range"
                  min="0"
                  max={Math.max(0, repro.cuadros.length - 1)}
                  bind:value={indice}
                  oninput={() => detener()}
                  class="flex-1 cursor-pointer accent-accion"
                  aria-label="Línea de tiempo real"
                  data-testid="repro-slider"
                />
                <span class="text-xs font-mono text-secundario tabular-nums">{duracion(transcurridoS)}</span>
              </div>
            </div>
          </div>

          {#if repro.hitos.length > 0}
            <div class="flex flex-wrap gap-1.5 mb-2">
              {#each repro.hitos as h, idx (`${h.ts}-${idx}`)}
                <button
                  type="button"
                  class="px-2 py-1 rounded text-[11px] font-semibold border cursor-pointer {h.tipo === 'mayday'
                    ? 'bg-mayday-fondo border-mayday text-mayday-texto'
                    : 'bg-superficie-alt border-suave text-secundario hover:text-primario'}"
                  onclick={() => {
                    detener();
                    irAHito(h.ts);
                  }}
                >
                  {horaServidor(h.ts)} · {h.etiqueta}
                </button>
              {/each}
            </div>
          {/if}

          <div class="flex-1 min-h-0 flex flex-col">
            <Mapa
              {marcadores}
              rastros={lineas}
              {zona}
              {zonaUtm}
              {hemisferio}
              {enfocado}
              onenfocar={(c) => (enfocado = enfocado === c ? null : c)}
              antiguos={false}
            >
              {#snippet superpuesto()}
                {#if cuadro && cuadro.alarmas.length > 0}
                  <div class="flex flex-wrap gap-1.5">
                    {#each cuadro.alarmas as al (al.id)}
                      <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-mayday text-sobre-mayday" data-testid="repro-alarma">
                        MAYDAY: {al.nombre} ({al.estado})
                      </span>
                    {/each}
                  </div>
                {/if}
              {/snippet}
            </Mapa>
          </div>
        </section>
      {/if}
    {/if}
  </main>
</div>
