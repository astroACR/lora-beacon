<script lang="ts">
  // Pantalla 3: vista operativa, tablero partido a 1280 × 800 (SIS-UI-01, D34). Columna izquierda:
  // banners de mayday (sobre el mapa, no a todo el ancho, para que la lista de 480 px quede entera)
  // y el mapa provisional con la grilla UTM. Columna derecha: la lista de personal.
  // P5: bajo los banners, los avisos de equipos sin enlazar y de nodos no identificados (D78); sobre
  // el mapa, los selectores de rastro y rotación, "Armar cuadrilla" y la tarjeta del bombero, nodo o
  // cuadrilla elegida; abajo, el simulador (solo con --demo, A18). La vista RF y el cierre, en P7.
  // P6: el mapa offline de la zona (si existe) con los rastros por T_rastro, los repetidores y el PM.
  import AvisosColumna from '../components/AvisosColumna.svelte';
  import BarraSimulador from '../components/BarraSimulador.svelte';
  import PersonnelPanel from '../components/PersonnelPanel.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import SelectorIncidente from '../components/SelectorIncidente.svelte';
  import TarjetaCuadrilla from '../components/TarjetaCuadrilla.svelte';
  import TarjetaInspeccion from '../components/TarjetaInspeccion.svelte';
  import TopBar from '../components/TopBar.svelte';
  import { edad, horaServidor } from '../formato';
  import Mapa, { type Marcador, type Rastro } from '../map/Mapa.svelte';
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
  const antiguos = $derived(servidor.conexion === 'sin_conexion');
  const gw = $derived(gateway(servidor.entidades));
  const pm = $derived(pmActual(servidor.entidades));
  const clima = $derived(climaActual(servidor.entidades));
  const p2Conectada = $derived(servidor.pantallasSecundarias > 0);
  const mostrarLista = $derived(sesion.listaManual !== null ? sesion.listaManual : !p2Conectada);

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

  // Al mostrar u ocultar la lista lateral de 480 px, avisamos al contenedor para que MapLibre
  // reajuste su lienzo al nuevo ancho disponible sin tocar Mapa.svelte.
  $effect(() => {
    void mostrarLista;
    const id = requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
    return () => cancelAnimationFrame(id);
  });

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

  // Si el nodo enfocado desaparece (desenlace, identificación), se cierra la tarjeta.
  $effect(() => {
    if (enfocado && !(enfocado in servidor.entidades)) enfocado = null;
  });
</script>

<div class="flex flex-col bg-lienzo min-h-screen lg:h-screen lg:overflow-hidden" data-testid="pantalla-operativa">
  <TopBar {oncambiarperfil} vista="operativa" mostrarListaActual={mostrarLista} />
  <main class="flex-1 flex flex-col lg:flex-row min-h-0 lg:overflow-hidden">
    <div class="flex-1 flex flex-col min-w-0 lg:min-h-0 lg:overflow-y-auto" data-testid="columna-mapa">
      <PilaMayday />
      <AvisosColumna {enfocado} onenfocar={enfocar} />
      <Mapa
        {marcadores}
        rastros={lineas}
        {zona}
        zonaUtm={servidor.parametros?.zona_utm ?? 19}
        hemisferio={servidor.parametros?.hemisferio ?? 'S'}
        {enfocado}
        onenfocar={enfocar}
        {antiguos}
        seleccionando={seleccionMapa.destino !== null}
        onclicmapa={completarSeleccionMapa}
        oncancelarseleccion={cancelarSeleccionMapa}
      >
        {#snippet derecha()}<SelectorIncidente />{/snippet}
        {#snippet superpuesto()}
          <div class="flex flex-wrap items-center gap-2">
            {#if servidor.demo || servidor.datosSimulados}
              <span class="px-2.5 py-1 rounded-lg text-xs font-bold tracking-wide bg-superficie border-2 border-fuerte text-primario" data-testid="datos-simulados">
                DATOS SIMULADOS
              </span>
            {/if}
            {#if antiguos}
              <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-alerta-fondo border-2 border-alerta text-alerta-texto" data-testid="datos-antiguos">
                Datos antiguos · último dato del servidor hace {Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000))} s
              </span>
            {/if}
            {#if p2Conectada && !mostrarLista}
              <span
                class="px-2.5 py-1 rounded-lg text-xs font-semibold bg-superficie/95 border border-accion text-primario flex items-center gap-2 shadow-sm"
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
            <!-- SW-UI-11, A15: condiciones actuales (clima manual) en el puesto de mando -->
            <button
              type="button"
              class="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-superficie/95 border border-suave hover:border-fuerte text-primario shadow-sm cursor-pointer"
              onclick={() => abrirModal({ tipo: 'clima' })}
              title="Registrar o actualizar condiciones meteorológicas del puesto de mando (A15)"
              data-testid="clima-pill"
            >
              {#if clima}
                {clima.temp_c !== null ? `${clima.temp_c} °C` : 'Clima'}
                {#if clima.humedad_pct !== null}· HR {clima.humedad_pct}%{/if}
                {#if clima.viento_kmh !== null}· Viento {clima.viento_kmh} km/h{clima.viento_dir ? ` ${clima.viento_dir}` : ''}{/if}
                <span class="text-secundario">· {horaServidor(clima.ts_lectura)}</span>
              {:else}
                + Clima PM
              {/if}
            </button>
            {#if !pm}
              <button
                type="button"
                class="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-superficie/95 border border-fuerte text-primario shadow-sm cursor-pointer"
                onclick={() => abrirModal({ tipo: 'pm' })}
                title="El gateway no informa GNSS todavía (Q11): fija el PM a mano"
                data-testid="marcar-pm-sin-gnss"
              >
                + Marcar PM
              </button>
            {/if}
          </div>
        {/snippet}
        {#snippet tarjeta()}
          {#if enfocado?.startsWith('cuadrilla:')}
            <TarjetaCuadrilla clave={enfocado} oncerrar={() => (enfocado = null)} />
          {:else if enfocado}
            <TarjetaInspeccion clave={enfocado} oncerrar={() => (enfocado = null)} />
          {/if}
        {/snippet}
      </Mapa>
      {#if servidor.demo}<BarraSimulador {enfocado} />{/if}
    </div>
    {#if mostrarLista}
      <PersonnelPanel {enfocado} onenfocar={enfocar} {antiguos} />
    {/if}
  </main>
</div>
