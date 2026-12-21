<script lang="ts">
  // Vista Técnica de Radiofrecuencia (SW-UI-03, A16, A17, A23, D46, D64, D76, D86).
  // Componente autocontenido y reutilizable (sin TopBar ni cromo de página completa), pensado para
  // montarse tanto en screens/RF.svelte como en paneles multipantalla.
  import { onMount } from 'svelte';
  import { encode as codificarQr } from 'uqr';
  import { operar, textoError } from '../acciones';
  import { obtener } from '../api/cliente';
  import type { Nodo, RespuestaVersion } from '../api/tipos';
  import { edad, etiquetaPerfil, horaServidor, horaServidorSeg, textoUtm } from '../formato';
  import { plataforma } from '../plataforma';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, climaActual, gateway, nodos, pmActual, salud } from '../vista';

  interface Props {
    /** Oculta la cabecera interna del panel si el contenedor ya muestra título/navegación. */
    compacto?: boolean;
  }
  let { compacto = false }: Props = $props();

  const listaBomberos = $derived(bomberos(servidor.entidades));
  const listaInfra = $derived(nodos(servidor.entidades, 'infra'));
  const gw = $derived(gateway(servidor.entidades));
  const repetidores = $derived(listaInfra.filter((n) => n.tipo_dispositivo !== 'gateway'));
  const sinEnlazar = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const noIdentificados = $derived(nodos(servidor.entidades, 'no_identificado'));
  const enlace = $derived(salud(servidor.entidades));
  const pm = $derived(pmActual(servidor.entidades));
  const clima = $derived(climaActual(servidor.entidades));
  const uCanal = $derived(servidor.parametros?.u_canal_pct ?? 25);
  const bBaja = $derived(servidor.parametros?.b_baja_pct ?? 20);
  const uTerm = $derived(servidor.parametros?.u_term_c ?? 60);
  const rssiAlerta = $derived(servidor.parametros?.rssi_alerta_dbm ?? -115);

  interface FilaTelemetria {
    clave: string;
    equipo: string;
    nodeId: string;
    titular: string;
    modo: string | null;
    primerContacto: string | null;
    ultimoContacto: string | null;
    rssi: number | null;
    snr: number | null;
    hops: number | null;
    channelUtil: number | null;
    airUtilTx: number | null;
    batPct: number | null;
    ext: boolean;
    tempC: number | null;
    esInfra: boolean;
  }

  let filtroTabla = $state<'todos' | 'alertas' | 'infra'>('todos');
  type ColOrden = 'equipo' | 'contacto' | 'rssi' | 'bateria' | 'temp';
  let ordenarPor = $state<ColOrden | null>(null);
  let ordenAsc = $state(true);

  function alternarOrden(col: ColOrden): void {
    if (ordenarPor === col) {
      ordenAsc = !ordenAsc;
    } else {
      ordenarPor = col;
      ordenAsc = col === 'equipo';
    }
  }

  const filasNodos = $derived.by((): FilaTelemetria[] => {
    const r: FilaTelemetria[] = [];
    for (const n of listaInfra) {
      r.push({
        clave: `infra:${n.dispositivo_id}`,
        equipo: n.dispositivo_id ?? '—',
        nodeId: n.node_id_texto ?? '—',
        titular: n.tipo_dispositivo === 'gateway' ? 'Gateway PM' : 'Repetidor',
        modo: n.modo,
        primerContacto: n.primer_contacto,
        ultimoContacto: n.ultimo_contacto,
        rssi: n.rssi,
        snr: n.snr,
        hops: n.hops,
        channelUtil: n.channel_utilization,
        airUtilTx: n.air_util_tx,
        batPct: n.bat_pct,
        ext: n.alimentacion_externa,
        tempC: n.temp_c,
        esInfra: true,
      });
    }
    for (const b of listaBomberos) {
      if (!b.dispositivo_id) continue;
      r.push({
        clave: `bombero:${b.bombero_id}`,
        equipo: b.dispositivo_id,
        nodeId: b.node_id_texto ?? '—',
        titular: b.nombre,
        modo: b.modo,
        primerContacto: b.primer_contacto,
        ultimoContacto: b.ultimo_contacto,
        rssi: b.rssi,
        snr: b.snr,
        hops: b.hops,
        channelUtil: b.channel_utilization,
        airUtilTx: b.air_util_tx,
        batPct: b.bat_pct,
        ext: b.alimentacion_externa,
        tempC: b.temp_c,
        esInfra: false,
      });
    }
    for (const n of sinEnlazar) {
      r.push({
        clave: `sin_enlazar:${n.dispositivo_id}`,
        equipo: n.dispositivo_id ?? '—',
        nodeId: n.node_id_texto ?? '—',
        titular: 'Sin enlazar',
        modo: n.modo,
        primerContacto: n.primer_contacto,
        ultimoContacto: n.ultimo_contacto,
        rssi: n.rssi,
        snr: n.snr,
        hops: n.hops,
        channelUtil: n.channel_utilization,
        airUtilTx: n.air_util_tx,
        batPct: n.bat_pct,
        ext: n.alimentacion_externa,
        tempC: n.temp_c,
        esInfra: false,
      });
    }
    for (const n of noIdentificados) {
      r.push({
        clave: `no_identificado:${n.node_id}`,
        equipo: 'No identificado',
        nodeId: n.node_id_texto ?? '—',
        titular: n.ajeno ? 'Ajeno' : 'Desconocido',
        modo: n.modo,
        primerContacto: n.primer_contacto,
        ultimoContacto: n.ultimo_contacto,
        rssi: n.rssi,
        snr: n.snr,
        hops: n.hops,
        channelUtil: n.channel_utilization,
        airUtilTx: n.air_util_tx,
        batPct: n.bat_pct,
        ext: n.alimentacion_externa,
        tempC: n.temp_c,
        esInfra: false,
      });
    }
    return r;
  });

  function esAlertaRf(f: FilaTelemetria): boolean {
    const rssiBajo = f.rssi !== null && f.rssi < rssiAlerta;
    const batBaja = !f.ext && f.batPct !== null && f.batPct < bBaja;
    const tempAlta = f.tempC !== null && f.tempC > uTerm;
    return rssiBajo || batBaja || tempAlta;
  }

  const filasVisibles = $derived.by((): FilaTelemetria[] => {
    const filtradas = filasNodos.filter((f) => {
      if (filtroTabla === 'alertas') return esAlertaRf(f);
      if (filtroTabla === 'infra') return f.esInfra;
      return true;
    });
    if (!ordenarPor) return filtradas;
    const dir = ordenAsc ? 1 : -1;
    const numVal = (v: number | null, defecto: number) => (v === null ? defecto : v);
    return [...filtradas].sort((a, b) => {
      if (ordenarPor === 'equipo') return dir * a.equipo.localeCompare(b.equipo, 'es', { numeric: true });
      if (ordenarPor === 'contacto') {
        const ta = a.ultimoContacto ? Date.parse(a.ultimoContacto) : -Infinity;
        const tb = b.ultimoContacto ? Date.parse(b.ultimoContacto) : -Infinity;
        return dir * (ta - tb);
      }
      if (ordenarPor === 'rssi') return dir * (numVal(a.rssi, -999) - numVal(b.rssi, -999));
      if (ordenarPor === 'bateria') {
        const ba = a.ext ? 101 : numVal(a.batPct, -1);
        const bb = b.ext ? 101 : numVal(b.batPct, -1);
        return dir * (ba - bb);
      }
      return dir * (numVal(a.tempC, -999) - numVal(b.tempC, -999));
    });
  });

  // A16: Uso del canal y tiempo en aire TX desde DeviceMetrics (prioriza gateway si informa, si no promedio/máximo de los nodos).
  const canalResumen = $derived.by(() => {
    const conCanal = filasNodos.filter((f) => f.channelUtil !== null);
    const conTx = filasNodos.filter((f) => f.airUtilTx !== null);
    const fuenteGw = filasNodos.find((f) => f.clave.startsWith('infra:GW') && f.channelUtil !== null);
    const channelUtil = fuenteGw?.channelUtil ?? (conCanal.length ? Math.max(...conCanal.map((f) => f.channelUtil!)) : null);
    const airUtilTx =
      fuenteGw?.airUtilTx ?? (conTx.length ? conTx.reduce((a, b) => a + b.airUtilTx!, 0) / conTx.length : null);
    const promedio = conCanal.length ? conCanal.reduce((a, b) => a + b.channelUtil!, 0) / conCanal.length : null;
    return { channelUtil, airUtilTx, promedio, nodosConDato: conCanal.length };
  });

  const canalExcede = $derived(canalResumen.channelUtil !== null && canalResumen.channelUtil >= uCanal);
  const anchoBarraCanal = $derived(
    canalResumen.channelUtil === null ? 0 : Math.min(100, Math.round((canalResumen.channelUtil / uCanal) * 100)),
  );

  function etiquetaModo(m: string | null): string {
    switch (m) {
      case 'wearable':
        return 'Wearable';
      case 'repetidor':
        return 'Repetidor';
      case 'gateway':
        return 'Gateway';
      case 'desconocido':
        return 'Desconocido';
      default:
        return 'Sin dato';
    }
  }

  function energiaNodo(n: Nodo): string {
    if (n.alimentacion_externa) return 'Alimentación externa';
    if (n.bat_pct === null) return '—';
    return `${n.bat_pct}%`;
  }

  // D40: Conexión de tablet por WiFi local (QR offline en SVG + selección de IP LAN).
  let urlsLan = $state<string[]>([...servidor.urlsLan]);
  let urlSeleccionada = $state(servidor.urlsLan[0] ?? '');
  let requiereTokenPm = $state(servidor.requiereTokenPm);
  let rotandoToken = $state(false);
  let versionCargada = $state(servidor.urlsLan.length > 0);
  let errorVersion = $state(false);
  let copiado = $state(false);

  async function cargarVersionLan(): Promise<void> {
    try {
      const v = await obtener<RespuestaVersion>('/api/version');
      urlsLan = Array.isArray(v.urls_lan) ? v.urls_lan : [];
      requiereTokenPm = Boolean(v.requiere_token_pm);
      if (typeof v.token_pm === 'string' && v.token_pm) {
        plataforma.fijarTokenPm(v.token_pm);
      }
      if (!urlsLan.includes(urlSeleccionada)) {
        urlSeleccionada = urlsLan[0] ?? '';
      }
      errorVersion = false;
    } catch {
      errorVersion = urlsLan.length === 0;
    } finally {
      versionCargada = true;
    }
  }

  onMount(() => {
    void cargarVersionLan();
  });

  async function rotarAccesoLan(): Promise<void> {
    if (rotandoToken) return;
    rotandoToken = true;
    try {
      const r = await operar<{ token_pm: string; urls_lan?: string[] }>('POST', '/api/token-pm/rotar');
      if (r.token_pm) {
        plataforma.fijarTokenPm(r.token_pm);
      }
      if (Array.isArray(r.urls_lan)) {
        urlsLan = r.urls_lan;
        urlSeleccionada = urlsLan[0] ?? '';
      } else {
        await cargarVersionLan();
      }
      avisar('Token de acceso LAN rotado. Escanea el nuevo QR en la tablet.', 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      rotandoToken = false;
    }
  }

  const qrSvg = $derived.by(() => {
    if (!urlSeleccionada) return null;
    const qr = codificarQr(urlSeleccionada, { ecc: 'M', border: 2 });
    const segmentos: string[] = [];
    for (let y = 0; y < qr.size; y++) {
      const fila = qr.data[y];
      for (let x = 0; x < qr.size; x++) {
        if (fila[x]) segmentos.push(`M${x} ${y}h1v1h-1z`);
      }
    }
    return { size: qr.size, path: segmentos.join('') };
  });

  async function copiarDireccion(): Promise<void> {
    if (!urlSeleccionada) return;
    try {
      await navigator.clipboard?.writeText(urlSeleccionada);
      copiado = true;
      avisar('Dirección copiada para ingresar en la tablet.', 'ok');
      setTimeout(() => (copiado = false), 2000);
    } catch {
      avisar('No se pudo copiar automáticamente; copia la dirección desde el campo de texto.', 'warn');
    }
  }
</script>

<div class="space-y-5 @container" data-testid="panel-rf">
  {#if !compacto}
    <div>
      <h1 class="text-xl font-bold text-primario">Vista Técnica de Radiofrecuencia (LoRa 915–928 MHz)</h1>
      <p class="text-xs text-secundario">Región ANZ · Canal privado cifrado · Preset ShortSlow (SF8 / 250 kHz) · CLIENT_MUTE / ROUTER</p>
    </div>
  {/if}

  <!-- Uso del canal LoRa + Clima en el Puesto de Mando -->
  <div class="grid grid-cols-1 @[760px]:grid-cols-3 gap-4">
    <section class="@[760px]:col-span-2 bg-superficie border border-suave rounded-xl p-4 space-y-2.5" data-testid="rf-uso-canal">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-sm font-bold text-primario">Uso del Canal LoRa (umbral máximo: {uCanal}%)</span>
        {#if canalResumen.channelUtil !== null}
          <span
            class="px-2.5 py-0.5 rounded text-xs font-bold {canalExcede ? 'bg-alerta-fondo text-alerta-texto border border-alerta' : 'bg-ok-fondo text-ok-texto'}"
            data-testid="rf-canal-valor"
          >
            {canalResumen.channelUtil.toFixed(1)}% {canalExcede ? '· Sobre umbral' : '· Óptimo'}
          </span>
        {:else}
          <span class="text-xs font-semibold text-secundario" data-testid="rf-canal-valor">Sin telemetría de canal</span>
        {/if}
      </div>
      <div class="w-full h-3 rounded-full bg-superficie-alt overflow-hidden border border-suave">
        <div
          class="h-full rounded-full transition-all {canalExcede ? 'bg-alerta' : 'bg-ok'}"
          style="width: {anchoBarraCanal}%"
        ></div>
      </div>
      <div class="flex flex-wrap gap-4 text-xs text-secundario">
        <span>
          <strong class="text-primario">channel_utilization:</strong>
          {canalResumen.channelUtil === null ? '—' : `${canalResumen.channelUtil.toFixed(1)}%`}
          {#if canalResumen.promedio !== null}
            (prom. {canalResumen.promedio.toFixed(1)}% en {canalResumen.nodosConDato} nodos)
          {/if}
        </span>
        <span>
          <strong class="text-primario">air_util_tx:</strong>
          {canalResumen.airUtilTx === null ? '—' : `${canalResumen.airUtilTx.toFixed(2)}%`}
        </span>
      </div>
    </section>

    <!-- Clima manual del puesto de mando -->
    <section class="bg-superficie border border-suave rounded-xl p-4 flex flex-col justify-between gap-3" data-testid="rf-clima">
      <div>
        <div class="flex items-center justify-between gap-2 mb-1.5">
          <span class="text-xs font-bold uppercase tracking-wider text-secundario">Clima Puesto de Mando</span>
          {#if clima}
            <span class="text-[11px] font-semibold text-secundario">Lectura {horaServidor(clima.ts_lectura)}</span>
          {/if}
        </div>
        {#if clima}
          <div class="text-sm font-bold text-primario">
            {clima.temp_c !== null ? `${clima.temp_c} °C` : '—'}
            · HR {clima.humedad_pct !== null ? `${clima.humedad_pct}%` : '—'}
            · Viento {clima.viento_kmh !== null ? `${clima.viento_kmh} km/h` : '—'}{clima.viento_dir ? ` ${clima.viento_dir}` : ''}
          </div>
          {#if clima.observacion}
            <div class="text-xs text-secundario mt-0.5">{clima.observacion}</div>
          {/if}
          <div class="text-[11px] text-secundario mt-1">
            Fuente: {clima.fuente} · Perfil {etiquetaPerfil(clima.perfil)}
          </div>
        {:else}
          <p class="text-xs text-secundario">Sin lectura meteorológica registrada todavía.</p>
        {/if}
      </div>
      <button
        type="button"
        class="btn-base btn-secundario text-xs w-full"
        onclick={() => abrirModal({ tipo: 'clima' })}
        data-testid="rf-editar-clima"
      >
        {clima ? 'Actualizar clima' : 'Registrar clima manual'}
      </button>
    </section>
  </div>

  <!-- A17 / D46 / D76 / D86 / A23: Infraestructura (Gateway + PM y Repetidores) -->
  <div class="grid grid-cols-1 @[760px]:grid-cols-3 gap-4">
    <!-- Gateway & Puesto de Mando -->
    <div class="bg-superficie border border-suave rounded-xl p-4 flex flex-col justify-between gap-3" data-testid="rf-card-gateway">
      <div>
        <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
          <span class="text-xs font-bold uppercase tracking-wider text-secundario">Infraestructura · USB Datos</span>
          <span
            class="px-2 py-0.5 rounded text-xs font-bold {enlace?.conectado
              ? 'bg-ok-fondo text-ok-texto'
              : 'bg-alerta-fondo text-alerta-texto border border-alerta'}"
          >
            {enlace?.conectado ? 'GATEWAY CONECTADO' : 'SIN ENLACE USB'}
          </span>
        </div>
        <div class="text-base font-bold text-primario">{gw?.dispositivo_id ?? 'GW'} · Puesto de Mando</div>
        <div class="text-xs text-secundario mt-1.5 space-y-1">
          <!-- D104 y D112: salud del servidor -->
          <div data-testid="rf-salud-servidor">
            Procesador: <strong class={servidor.saludServidor?.procesador?.activo === false ? 'text-alerta-texto' : 'text-primario'}
              >{servidor.saludServidor?.procesador?.activo === false ? 'DETENIDO' : 'activo'}</strong>
            · Paquetes descartados: <strong class="text-primario">{servidor.saludServidor?.paquetes_descartados ?? 0}</strong>
          </div>
          <div>
            Modo reportado (latido): <strong class="text-primario">{etiquetaModo(gw?.modo ?? null)}</strong>
          </div>
          <div>
            Primera recepción: <strong class="text-primario">{horaServidorSeg(gw?.primer_contacto)}</strong>
            · Último contacto: <strong class="text-primario">{gw?.ultimo_contacto ? `hace ${edad(segundosDesde(gw.ultimo_contacto))}` : '—'}</strong>
          </div>
          <div>
            Posición PM ({pm ? (pm.fuente === 'manual' ? 'manual' : 'GNSS gateway') : 'sin fijar'}):
            <strong class="text-primario" data-testid="rf-pm-utm">{pm ? textoUtm(pm.posicion.utm) : 'Sin posición'}</strong>
          </div>
          {#if pm?.posicion_gateway && pm.fuente === 'manual'}
            <div class="text-[11px]">GNSS gateway: {textoUtm(pm.posicion_gateway.utm)}</div>
          {/if}
        </div>
      </div>
      <button
        type="button"
        class="btn-base btn-secundario text-xs w-full"
        onclick={() => abrirModal({ tipo: 'pm' })}
        data-testid="rf-editar-pm"
      >
        {pm ? 'Corregir posición PM' : 'Marcar posición PM'}
      </button>
    </div>

    <!-- Repetidores (D46, A17, A23) -->
    {#each repetidores as rep (rep.dispositivo_id)}
      <div class="bg-superficie border border-suave rounded-xl p-4 flex flex-col justify-between gap-3" data-testid="rf-card-repetidor" data-equipo={rep.dispositivo_id}>
        <div>
          <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
            <span class="text-xs font-bold uppercase tracking-wider text-secundario">Infraestructura · Sin USB</span>
            <span class="px-2 py-0.5 rounded text-xs font-bold bg-superficie-alt text-primario border border-suave">
              {etiquetaModo(rep.modo).toUpperCase()}
            </span>
          </div>
          <div class="text-base font-bold text-primario">{rep.dispositivo_id} ({rep.node_id_texto ?? '—'})</div>
          <div class="text-xs text-secundario mt-1.5 space-y-1">
            <div>Alimentación: <strong class="text-primario">{energiaNodo(rep)}</strong></div>
            <div>
              Enlace al PM:
              <strong class="text-primario">
                {rep.rssi === null ? 'sin datos RF' : `RSSI ${rep.rssi} dBm · SNR ${rep.snr ?? '—'} dB (${rep.hops ?? '—'} saltos)`}
              </strong>
            </div>
            <div>
              Primera recepción: <strong class="text-primario">{horaServidorSeg(rep.primer_contacto)}</strong>
              · Último contacto: <strong class="text-primario">{rep.ultimo_contacto ? `hace ${edad(segundosDesde(rep.ultimo_contacto))}` : '—'}</strong>
            </div>
            <div>
              Posición ({rep.posicion_fuente === 'manual' ? 'manual' : rep.posicion_fuente === 'gnss' ? 'GNSS' : 'sin fijar'}):
              <strong class="text-primario">{rep.posicion ? textoUtm(rep.posicion.utm) : 'Sin posición'}</strong>
            </div>
          </div>
        </div>
        <button
          type="button"
          class="btn-base btn-secundario text-xs w-full"
          onclick={() => abrirModal({ tipo: 'infra_pos', dispositivo_id: rep.dispositivo_id! })}
          data-testid="rf-editar-infra-{rep.dispositivo_id}"
        >
          Posición manual
        </button>
      </div>
    {/each}
  </div>

  <!-- Tabla de Telemetría RF y Primera Recepción por Nodo -->
  <div class="bg-superficie border border-suave rounded-xl overflow-hidden" data-testid="rf-tabla-nodos">
    <div class="px-4 py-3 border-b border-suave flex flex-wrap items-center justify-between gap-2">
      <div>
        <span class="font-bold text-sm text-primario">Telemetría RF y Primera Recepción por Nodo ({filasVisibles.length} de {filasNodos.length})</span>
        <div class="text-xs text-secundario">Modo según latido · Primera recepción independiente de llegadas SCI 211</div>
      </div>
      <div class="inline-flex rounded-lg border border-suave bg-superficie-alt p-0.5 text-xs font-semibold" role="group" aria-label="Filtrar tabla RF" data-testid="rf-filtros-tabla">
        {#each [['todos', 'Todos'], ['alertas', 'Alertas RF'], ['infra', 'Infraestructura']] as [id, label] (id)}
          <button
            type="button"
            class="px-2.5 py-1 rounded-md cursor-pointer {filtroTabla === id ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
            onclick={() => (filtroTabla = id as 'todos' | 'alertas' | 'infra')}
            data-testid="rf-filtro-{id}"
          >
            {label}
          </button>
        {/each}
      </div>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-left border-collapse text-xs">
        <thead>
          <tr class="bg-superficie-alt border-b border-suave text-secundario">
            <th class="py-2.5 px-3">
              <button type="button" class="font-bold hover:text-primario cursor-pointer" onclick={() => alternarOrden('equipo')}>
                Equipo {ordenarPor === 'equipo' ? (ordenAsc ? '▲' : '▼') : ''}
              </button>
            </th>
            <th class="py-2.5 px-3">Node ID</th>
            <th class="py-2.5 px-3">Titular / Rol</th>
            <th class="py-2.5 px-3">Modo (latido)</th>
            <th class="py-2.5 px-3">1.ª recepción</th>
            <th class="py-2.5 px-3">
              <button type="button" class="font-bold hover:text-primario cursor-pointer" onclick={() => alternarOrden('contacto')}>
                Último contacto {ordenarPor === 'contacto' ? (ordenAsc ? '▲' : '▼') : ''}
              </button>
            </th>
            <th class="py-2.5 px-3">
              <button type="button" class="font-bold hover:text-primario cursor-pointer" onclick={() => alternarOrden('rssi')}>
                RSSI {ordenarPor === 'rssi' ? (ordenAsc ? '▲' : '▼') : ''}
              </button>
            </th>
            <th class="py-2.5 px-3">SNR</th>
            <th class="py-2.5 px-3">Saltos</th>
            <th class="py-2.5 px-3">Canal / TX</th>
            <th class="py-2.5 px-3">
              <button type="button" class="font-bold hover:text-primario cursor-pointer" onclick={() => alternarOrden('bateria')}>
                Batería {ordenarPor === 'bateria' ? (ordenAsc ? '▲' : '▼') : ''}
              </button>
            </th>
            <th class="py-2.5 px-3">
              <button type="button" class="font-bold hover:text-primario cursor-pointer" onclick={() => alternarOrden('temp')}>
                Temp {ordenarPor === 'temp' ? (ordenAsc ? '▲' : '▼') : ''}
              </button>
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-suave">
          {#each filasVisibles as f (f.clave)}
            <tr class="hover:bg-superficie-alt/50" data-testid="rf-fila-nodo" data-equipo={f.equipo}>
              <td class="py-2 px-3 font-mono font-bold text-primario">{f.equipo}</td>
              <td class="py-2 px-3 font-mono text-secundario">{f.nodeId}</td>
              <td class="py-2 px-3 font-medium text-primario">{f.titular}</td>
              <td class="py-2 px-3 text-primario" data-testid="rf-modo">{etiquetaModo(f.modo)}</td>
              <td class="py-2 px-3 font-mono text-primario tabular-nums" data-testid="rf-primer-contacto">{horaServidorSeg(f.primerContacto)}</td>
              <td class="py-2 px-3 text-secundario tabular-nums">
                {f.ultimoContacto ? `hace ${edad(segundosDesde(f.ultimoContacto))}` : 'nunca'}
              </td>
              <td class="py-2 px-3 font-mono {f.rssi !== null && f.rssi < rssiAlerta ? 'font-bold text-alerta-texto' : 'text-primario'}">
                {f.rssi === null ? '—' : `${f.rssi} dBm`}
              </td>
              <td class="py-2 px-3 font-mono text-primario">{f.snr === null ? '—' : `${f.snr} dB`}</td>
              <td class="py-2 px-3 text-primario">{f.hops ?? '—'}</td>
              <td class="py-2 px-3 font-mono text-primario">
                {f.channelUtil === null ? '—' : `${f.channelUtil.toFixed(1)}%`}
                {#if f.airUtilTx !== null}
                  <span class="text-secundario">/ {f.airUtilTx.toFixed(1)}%</span>
                {/if}
              </td>
              <td class="py-2 px-3 font-semibold {!f.ext && f.batPct !== null && f.batPct < bBaja ? 'text-alerta-texto' : 'text-primario'}">
                {f.ext ? 'ext.' : f.batPct === null ? '—' : `${f.batPct}%`}
              </td>
              <td class="py-2 px-3 font-semibold {f.tempC !== null && f.tempC > uTerm ? 'text-alerta-texto' : 'text-primario'}">
                {f.tempC === null ? '—' : `${Math.round(f.tempC)} °C`}
              </td>
            </tr>
          {:else}
            <tr>
              <td colspan="12" class="py-4 px-3 text-center text-secundario">Sin nodos que coincidan con el filtro seleccionado.</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </div>

  <!-- Conexión de la app de la tablet (WiFi local + QR 100 % offline) -->
  <section
    class="bg-superficie border border-suave rounded-xl p-4 flex flex-col @[640px]:flex-row @[640px]:items-center justify-between gap-4"
    data-testid="rf-conexion-tablet"
  >
    <div class="space-y-2.5 flex-1 min-w-0">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-xs font-bold uppercase tracking-wider text-secundario">Conexión de tablet (WiFi local)</span>
        <span class="px-2 py-0.5 rounded text-[11px] font-semibold bg-superficie-alt text-secundario border border-suave">
          mDNS _lorabeacon._tcp
        </span>
      </div>
      <p class="text-xs text-secundario">
        Abre la app Android en la tablet conectada al mismo WiFi o hotspot del Puesto de Mando. Si no detecta el servidor sola, escanea este QR o ingresa la dirección.
      </p>

      {#if urlsLan.length > 0}
        {#if urlsLan.length > 1}
          <div class="flex flex-wrap items-center gap-2">
            <label for="rf-selector-ip-lan" class="text-xs font-semibold text-secundario">Interfaz LAN:</label>
            <select
              id="rf-selector-ip-lan"
              class="campo h-9 w-auto min-w-52 text-xs font-mono"
              bind:value={urlSeleccionada}
              data-testid="rf-selector-ip"
            >
              {#each urlsLan as u (u)}
                <option value={u}>{u}</option>
              {/each}
            </select>
          </div>
        {/if}

        <div class="flex flex-wrap items-center gap-2">
          <code
            class="px-3 py-2 rounded-lg bg-superficie-alt border border-suave font-mono text-xs font-bold text-primario select-all break-all"
            data-testid="rf-tablet-url"
          >
            {urlSeleccionada}
          </code>
          <button
            type="button"
            class="btn-base btn-secundario text-xs"
            onclick={copiarDireccion}
            data-testid="rf-copiar-url"
          >
            {copiado ? 'Copiada' : 'Copiar dirección'}
          </button>
          {#if requiereTokenPm}
            <button
              type="button"
              class="btn-base btn-secundario text-xs"
              disabled={rotandoToken}
              onclick={rotarAccesoLan}
              data-testid="rf-rotar-token"
            >
              {rotandoToken ? 'Rotando…' : 'Rotar acceso'}
            </button>
          {/if}
        </div>
        <p class="text-[11px] text-secundario">
          Recuerda iniciar el servidor con <code class="font-mono text-primario">--lan</code> para aceptar conexiones desde la tablet.
        </p>
      {:else if !versionCargada}
        <p class="text-xs text-secundario">Consultando direcciones de red local…</p>
      {:else}
        <div
          class="p-3 rounded-lg bg-alerta-fondo border border-alerta text-xs text-alerta-texto"
          data-testid="rf-tablet-sin-ip"
        >
          {errorVersion
            ? 'No se pudo consultar /api/version en el servidor local.'
            : 'No se detectó una IP de red local. Conecta esta laptop al WiFi o hotspot del Puesto de Mando e inicia el servidor con --lan.'}
        </div>
      {/if}
    </div>

    {#if qrSvg}
      <div class="shrink-0 flex flex-col items-center gap-1.5 self-center @[640px]:self-auto">
        <div class="bg-gris-0 p-2 rounded-xl border border-suave" data-testid="rf-tablet-qr">
          <svg
            viewBox="0 0 {qrSvg.size} {qrSvg.size}"
            class="w-36 h-36 block"
            shape-rendering="crispEdges"
            role="img"
            aria-label="Código QR con la dirección local del servidor"
          >
            <rect width={qrSvg.size} height={qrSvg.size} fill="var(--gris-0)" />
            <path d={qrSvg.path} fill="var(--gris-950)" />
          </svg>
        </div>
        <span class="text-[11px] text-secundario">QR generado sin internet</span>
      </div>
    {/if}
  </section>
</div>
