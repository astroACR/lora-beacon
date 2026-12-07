<script lang="ts">
  // Pantalla 3: mapa a la izquierda; a la derecha, la ventana "Alarmas" sobre la lista de personal
  // (D87). La ventana no cubre filas ni cambia el espacio del mapa; Alarmas y el registro se
  // desplazan por separado cuando su contenido no cabe (D88).
  // Sobre el mapa van los selectores de rastro y rotación, "Armar cuadrilla" y la tarjeta del
  // bombero, nodo o cuadrilla elegida; abajo, el simulador (solo con --demo, A18). La vista RF y el
  // cierre, en P7.
  // P6: el mapa offline de la zona (si existe) con los rastros por T_rastro, los repetidores y el PM.
  import type { Alarma } from '../api/tipos';
  import AvisosColumna from '../components/AvisosColumna.svelte';
  import BarraSimulador from '../components/BarraSimulador.svelte';
  import DivisorPanel from '../components/DivisorPanel.svelte';
  import PanelAlertas from '../components/PanelAlertas.svelte';
  import PersonnelPanel from '../components/PersonnelPanel.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import SelectorIncidente from '../components/SelectorIncidente.svelte';
  import TarjetaCuadrilla from '../components/TarjetaCuadrilla.svelte';
  import TarjetaInspeccion from '../components/TarjetaInspeccion.svelte';
  import Toasts from '../components/Toasts.svelte';
  import TopBar from '../components/TopBar.svelte';
  import { edad, horaServidor } from '../formato';
  import Mapa, { type Marcador, type Rastro } from '../map/Mapa.svelte';
  import {
    HORIZONTAL_MAX,
    HORIZONTAL_MIN,
    VERTICAL_MAX,
    VERTICAL_MIN,
    aplicarPreset,
    fijarHorizontalPx,
    fijarVerticalPct,
    layout,
    presetActual,
  } from '../stores/layout.svelte';
  import { cargarMapas } from '../stores/mapas.svelte';
  import { abrirModal, cancelarSeleccionMapa, completarSeleccionMapa, seleccionMapa } from '../stores/modal.svelte';
  import { agregarPosiciones, cargarRastros, rastros, visibles } from '../stores/rastros.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { alternarListaManual, resetearListaManual, sesion } from '../stores/sesion.svelte';
  import { bomberos, climaActual, cuadrillas, gateway, incidente, nodos, pmActual } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  let enfocado = $state<string | null>(null);
  let simuladorAbierto = $state(false);
  let mapaRef = $state<{ centrarEn: (lat: number, lon: number) => void } | null>(null);
  let mainEl = $state<HTMLElement | null>(null);
  let anchoVentana = $state(typeof window !== 'undefined' ? window.innerWidth : 1280);
  let altoVentana = $state(typeof window !== 'undefined' ? window.innerHeight : 800);
  let arrastrandoDivisor = $state(false);
  const antiguos = $derived(servidor.conexion === 'sin_conexion');
  const gw = $derived(gateway(servidor.entidades));
  const pm = $derived(pmActual(servidor.entidades));
  const clima = $derived(climaActual(servidor.entidades));
  const p2Conectada = $derived(servidor.pantallasSecundarias > 0);
  const mostrarLista = $derived(sesion.listaManual !== null ? sesion.listaManual : !p2Conectada);
  const esVertical = $derived(anchoVentana < 1024 || altoVentana > anchoVentana);
  const anchoListaSeguro = $derived(Math.min(layout.horizontalPx, Math.max(HORIZONTAL_MIN, anchoVentana - 360)));
  const presetActivo = $derived(presetActual(esVertical));

  // Cuando Pantalla 2 se conecta o desconecta, limpiamos cualquier anulación manual para aplicar el
  // comportamiento automático (expandir mapa en 2 pantallas, o volver al default de 1 pantalla).
  let p2Previo: boolean | null = null;
  $effect(() => {
    const actual = p2Conectada;
    if (p2Previo !== null && actual !== p2Previo) {
      resetearListaManual();
    }
    p2Previo = actual;
  });

  function moverDivisor(deltaPx: number): void {
    if (!esVertical) {
      fijarHorizontalPx(anchoListaSeguro - deltaPx);
      return;
    }
    const altoMain = mainEl?.clientHeight ?? Math.max(400, altoVentana - 56);
    fijarVerticalPct(layout.verticalPct + (deltaPx / altoMain) * 100);
  }

  const marcadores = $derived.by(() => {
    const r: Marcador[] = [];
    let pmDibujado = false;
    for (const n of nodos(servidor.entidades, 'infra')) {
      if (!n.posicion) continue;
      const esGw = n.tipo_dispositivo === 'gateway';
      if (esGw) pmDibujado = true;
      const energia = n.alimentacion_externa ? 'ext.' : n.bat_pct === null ? '—' : `${n.bat_pct}%`;
      r.push({
        clave: `infra:${n.dispositivo_id}`,
        clase: esGw ? 'gateway' : 'repetidor',
        estado: n.estado,
        etiqueta: esGw ? 'Puesto de Mando' : `${n.dispositivo_id} (${energia})`,
        lat: n.posicion.lat,
        lon: n.posicion.lon,
        utm: n.posicion.utm,
      });
    }
    if (!pmDibujado && pm) {
      r.push({
        clave: 'pm',
        clase: 'gateway',
        estado: 'ok',
        etiqueta: 'Puesto de Mando',
        lat: pm.posicion.lat,
        lon: pm.posicion.lon,
        utm: pm.posicion.utm,
      });
    }
    const cuadPorId = new Map(cuadrillas(servidor.entidades).map((c) => [c.id, c]));
    for (const b of bomberos(servidor.entidades)) {
      if (!b.posicion) continue;
      const cu = b.cuadrilla_id !== null ? cuadPorId.get(b.cuadrilla_id) : undefined;
      const mostrarDotacion =
        cu !== undefined && (cu.sin_wearable ?? 0) > 0 && (b.lider || (cu.con_wearable ?? 0) === 1);
      const dotacionBadge = mostrarDotacion ? (cu.dotacion_total ?? cu.miembros.length + (cu.sin_nominar ?? 0)) : null;
      const sufijo = b.estado === 'sin_reporte' ? ` (${edad(segundosDesde(b.ultimo_contacto))})` : '';
      const sufDot = !b.codigo_oficial && dotacionBadge ? ` · ×${dotacionBadge}` : '';
      const etq = b.codigo_oficial
        ? b.codigo_oficial
        : b.caracterizado
          ? b.nombre + sufDot + sufijo
          : `${b.dispositivo_id ?? 'Sin equipo'}${sufDot}${sufijo}`;
      r.push({
        clave: `bombero:${b.bombero_id}`,
        clase: 'bombero',
        estado: b.estado,
        etiqueta: etq,
        dispositivoId: b.dispositivo_id,
        nombre: b.nombre,
        caracterizado: b.caracterizado,
        codigoOficial: b.codigo_oficial,
        rango: b.rango,
        companiaColor: b.compania_color,
        companiaNombre: b.compania_nombre_corto,
        dotacionBadge,
        ...b.posicion,
      });
    }
    for (const n of nodos(servidor.entidades, 'sin_enlazar')) {
      if (!n.posicion) continue;
      r.push({
        clave: `sin_enlazar:${n.dispositivo_id}`,
        clase: 'sin_enlazar',
        estado: n.estado,
        etiqueta: `${n.dispositivo_id}`,
        dispositivoId: n.dispositivo_id,
        nombre: null,
        caracterizado: false,
        ...n.posicion,
      });
    }
    for (const n of nodos(servidor.entidades, 'no_identificado')) {
      if (!n.posicion) continue;
      // Forma "?" (A25); si está en mayday, la forma del mayday manda y el "?" va en el rótulo.
      const alarma = n.estado === 'mayday' || n.estado === 'cancelado_bombero';
      r.push({
        clave: `no_identificado:${n.node_id}`,
        clase: 'no_identificado',
        estado: alarma ? n.estado : 'no_identificado',
        etiqueta: `? ${n.node_id_texto}`,
        lat: n.posicion.lat,
        lon: n.posicion.lon,
        utm: n.posicion.utm,
      });
    }
    return r;
  });

  // Mapas offline (una vez por instancia del servidor) y recorridos por T_rastro (SIS-UBI-03): se
  // vuelven a pedir al cambiar de incidente o de T_rastro y al reconectar (lo que pasó mientras no
  // había conexión no llega por SSE).
  $effect(() => {
    void cargarMapas(servidor.instancia);
  });
  const inc = $derived(incidente(servidor.entidades));
  $effect(() => {
    const p = servidor.parametros;
    if (!inc || !p || servidor.conexion !== 'conectado') return;
    void cargarRastros(`${servidor.instancia}|${inc.id}|${inc.t_rastro}`, p.zona_utm, p.hemisferio);
  });
  $effect(() => {
    agregarPosiciones(bomberos(servidor.entidades));
  });
  const lineas = $derived.by(() => {
    const r: Rastro[] = [];
    for (const b of bomberos(servidor.entidades)) {
      const puntos = rastros.porBombero[b.bombero_id];
      if (puntos?.length) r.push({ clave: `bombero:${b.bombero_id}`, estado: b.estado, puntos: visibles(puntos, reloj.ahora) });
    }
    return r;
  });

  const zona = $derived.by(() => {
    const m = marcadores[0];
    const p = servidor.parametros;
    return m ? `${m.utm.zona}${m.utm.letra}` : p ? `${p.zona_utm}${p.hemisferio}` : '';
  });

  function enfocar(clave: string | null): void {
    // D86: al tocar el ícono del PM se abre un solo diálogo para corregir su posición o volver al GNSS.
    if (clave === 'pm' || (clave !== null && gw?.dispositivo_id && clave === `infra:${gw.dispositivo_id}`)) {
      enfocado = null;
      abrirModal({ tipo: 'pm' });
      return;
    }
    enfocado = enfocado === clave ? null : clave;
  }

  function centrarAlarma(a: Alarma): void {
    if (a.posicion) mapaRef?.centrarEn(a.posicion.lat, a.posicion.lon);
    if (a.bombero_id !== null) enfocado = `bombero:${a.bombero_id}`;
    else if (a.dispositivo_id === null) enfocado = `no_identificado:${a.node_id_texto}`;
    else enfocado = `sin_enlazar:${a.dispositivo_id}`;
  }

  // Si el nodo enfocado desaparece (desenlace, identificación), se cierra la tarjeta.
  $effect(() => {
    if (enfocado && !(enfocado in servidor.entidades)) enfocado = null;
  });
</script>

<svelte:window bind:innerWidth={anchoVentana} bind:innerHeight={altoVentana} />

<div class="flex flex-col bg-lienzo h-screen overflow-hidden" data-testid="pantalla-operativa" data-orientacion={esVertical ? 'vertical' : 'horizontal'}>
  <TopBar {oncambiarperfil} vista="operativa" mostrarListaActual={mostrarLista} />
  <main
    bind:this={mainEl}
    class="flex-1 flex {esVertical ? 'flex-col' : 'flex-row'} min-h-0 overflow-hidden"
  >
    <div
      class="flex flex-col min-w-0 min-h-0 overflow-y-auto {esVertical && mostrarLista ? '' : 'flex-1'} {esVertical
        ? 'min-h-[240px]'
        : 'min-w-[360px]'}"
      style={esVertical && mostrarLista ? `flex: 0 0 ${layout.verticalPct}%` : undefined}
      data-testid="columna-mapa"
    >
      <PilaMayday oncentrar={centrarAlarma} />
      <AvisosColumna parte="critico" />
    <div class="flex min-h-[420px] min-w-0 flex-1 flex-col lg:min-h-0 lg:overflow-hidden" data-testid="columna-mapa">
      <Mapa
        bind:this={mapaRef}
        {marcadores}
        rastros={lineas}
        {zona}
        zonaUtm={servidor.parametros?.zona_utm ?? 19}
        hemisferio={servidor.parametros?.hemisferio ?? 'S'}
        {enfocado}
        onenfocar={enfocar}
        {antiguos}
        redimensionando={arrastrandoDivisor}
        seleccionando={seleccionMapa.destino !== null}
        onclicmapa={completarSeleccionMapa}
        oncancelarseleccion={cancelarSeleccionMapa}
      >
        {#snippet derecha()}<SelectorIncidente />{/snippet}
        {#snippet superpuesto()}
          <div class="flex flex-wrap items-center gap-2">
            {#if antiguos}
              <span class="px-2.5 py-1.5 rounded-lg text-xs font-bold bg-alerta-fondo border border-alerta text-alerta-texto" data-testid="datos-antiguos">
                Datos antiguos · último dato hace {Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000))} s
              </span>
            {/if}
            {#if p2Conectada && !mostrarLista}
              <span
                class="ctrl-mapa px-2.5 py-1.5 text-xs flex items-center gap-2"
                data-testid="chip-mapa-expandido"
              >
                <span>Mapa expandido · Personal en P2</span>
                <button
                  type="button"
                  class="underline font-bold text-accion cursor-pointer"
                  onclick={() => alternarListaManual(false)}
                  data-testid="btn-mostrar-lista-chip"
                >
                  Mostrar lista aquí
                </button>
              </span>
            {/if}
            <!-- Condiciones meteorológicas en el puesto de mando -->
            <button
              type="button"
              class="ctrl-mapa h-9 px-2.5 text-xs cursor-pointer flex items-center gap-1"
              onclick={() => abrirModal({ tipo: 'clima' })}
              title="Registrar o actualizar condiciones meteorológicas del puesto de mando"
              data-testid="clima-pill"
            >
              {#if clima}
                {clima.temp_c !== null ? `${clima.temp_c} °C` : 'Clima'}
                {#if clima.humedad_pct !== null}· HR {clima.humedad_pct}%{/if}
                {#if clima.viento_kmh !== null}· Viento {clima.viento_kmh} km/h{clima.viento_dir ? ` ${clima.viento_dir}` : ''}{/if}
                <span>· {horaServidor(clima.ts_lectura)}</span>
              {:else}
                + Clima PM
              {/if}
            </button>
            {#if !pm}
              <button
                type="button"
                class="ctrl-mapa h-9 px-2.5 text-xs cursor-pointer"
                onclick={() => abrirModal({ tipo: 'pm' })}
                title="El gateway no informa GNSS todavía: fija el PM a mano"
                data-testid="marcar-pm-sin-gnss"
              >
                + Marcar PM
              </button>
            {/if}
          </div>
        {/snippet}
        {#snippet notificaciones()}
          <AvisosColumna parte="notificaciones" />
          <Toasts embebido={true} />
        {/snippet}
        {#snippet tarjeta()}
          {#if enfocado?.startsWith('cuadrilla:')}
            <TarjetaCuadrilla clave={enfocado} oncerrar={() => (enfocado = null)} />
          {:else if enfocado}
            <TarjetaInspeccion
              clave={enfocado}
              oncerrar={() => (enfocado = null)}
              oncentrar={(lat, lon) => mapaRef?.centrarEn(lat, lon)}
            />
          {/if}
        {/snippet}
      </Mapa>
      {#if servidor.demo}
        <div class="mx-2.5 mb-2 flex flex-col gap-1.5 shrink-0">
          <div class="flex items-center justify-between px-0.5">
            <button
              type="button"
              class="text-xs font-semibold text-accion underline underline-offset-2 decoration-accion/60 bg-alerta-fondo/60 border border-alerta/40 rounded px-2 py-0.5 cursor-pointer hover:bg-alerta-fondo"
              onclick={() => (simuladorAbierto = !simuladorAbierto)}
              aria-expanded={simuladorAbierto}
              data-testid="toggle-simulador"
            >
              {simuladorAbierto ? '▾ Ocultar simulador (datos simulados)' : '▸ Simulador de eventos (datos simulados)'}
            </button>
          </div>
          {#if simuladorAbierto}
            <BarraSimulador {enfocado} />
          {/if}
        </div>
      {/if}
    </div>
    </div>
    {#if mostrarLista}
      <DivisorPanel
        orientacion={esVertical ? 'vertical' : 'horizontal'}
        valorActual={esVertical ? layout.verticalPct : anchoListaSeguro}
        min={esVertical ? VERTICAL_MIN : HORIZONTAL_MIN}
        max={esVertical ? VERTICAL_MAX : HORIZONTAL_MAX}
        onmover={moverDivisor}
        onarrastre={(v) => (arrastrandoDivisor = v)}
        onreset={() => aplicarPreset('default', esVertical)}
      />
      <PersonnelPanel
        {enfocado}
        onenfocar={enfocar}
        {antiguos}
        anchoPx={anchoListaSeguro}
        {esVertical}
        preset={presetActivo}
        onpreset={(p) => aplicarPreset(p, esVertical)}
      />
    {/if}
    <div class="flex min-h-0 w-full flex-col lg:w-[480px] lg:shrink-0 lg:overflow-hidden" data-testid="columna-personal">
      <PanelAlertas {enfocado} onenfocar={enfocar} />
      <PersonnelPanel {enfocado} onenfocar={enfocar} {antiguos} />
    </div>
  </main>
</div>
