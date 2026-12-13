<script lang="ts">
  // Panel Mapa: listas laterales, mapa sin controles superpuestos y simulador plegable.
  import BarraSimulador from '../components/BarraSimulador.svelte';
  import OperationalFooter from '../components/OperationalFooter.svelte';
  import OperationalHeader from '../components/OperationalHeader.svelte';
  import PanelAlertas from '../components/PanelAlertas.svelte';
  import PersonnelPanel from '../components/PersonnelPanel.svelte';
  import TarjetaCuadrilla from '../components/TarjetaCuadrilla.svelte';
  import TarjetaInspeccion from '../components/TarjetaInspeccion.svelte';
  import Toasts from '../components/Toasts.svelte';
  import { edad } from '../formato';
  import Mapa, { type Marcador, type Rastro } from '../map/Mapa.svelte';
  import { cambiarVista, cargarMapas, mapas } from '../stores/mapas.svelte';
  import { abrirModal, cancelarSeleccionMapa, completarSeleccionMapa, seleccionMapa } from '../stores/modal.svelte';
  import { agregarPosiciones, cargarRastros, rastros, visibles } from '../stores/rastros.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { resetearListaManual, sesion } from '../stores/sesion.svelte';
  import type { Alarma } from '../api/tipos';
  import { bomberos, cuadrillas, gateway, incidente, nodos, pmActual } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  let enfocado = $state<string | null>(null);
  let simuladorAbierto = $state(false);
  let mostrarEtiquetas = $state(false);
  let mapaRef = $state<{
    centrarEn: (lat: number, lon: number) => void;
    acercar: () => void;
    alejar: () => void;
    encuadrarTodos: () => void;
  } | null>(null);
  let anchoVentana = $state(typeof window !== 'undefined' ? window.innerWidth : 1280);
  let altoVentana = $state(typeof window !== 'undefined' ? window.innerHeight : 800);
  const antiguos = $derived(servidor.conexion === 'sin_conexion');
  const gw = $derived(gateway(servidor.entidades));
  const pm = $derived(pmActual(servidor.entidades));
  const p2Conectada = $derived(servidor.pantallasSecundarias > 0);
  const mostrarLista = $derived(sesion.listaManual !== null ? sesion.listaManual : !p2Conectada);
  const esVertical = $derived(anchoVentana < 1024 || altoVentana > anchoVentana);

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

  function centrarAlarma(alarma: Alarma): void {
    if (alarma.posicion) mapaRef?.centrarEn(alarma.posicion.lat, alarma.posicion.lon);
  }

  // Si el nodo enfocado desaparece (desenlace, identificación), se cierra la tarjeta.
  $effect(() => {
    if (enfocado && !(enfocado in servidor.entidades)) enfocado = null;
  });
</script>

<svelte:window bind:innerWidth={anchoVentana} bind:innerHeight={altoVentana} />

<div class="flex h-screen flex-col overflow-hidden bg-lienzo" data-testid="pantalla-operativa" data-orientacion={esVertical ? 'vertical' : 'horizontal'}>
  <OperationalHeader
    {oncambiarperfil}
    seleccionando={seleccionMapa.destino !== null}
    oncancelarseleccion={cancelarSeleccionMapa}
  />
  <main
    class="grid min-h-0 flex-1 overflow-hidden {mostrarLista
      ? esVertical
        ? 'grid-cols-[minmax(150px,0.8fr)_minmax(270px,1.4fr)_minmax(170px,0.9fr)]'
        : 'grid-cols-[minmax(190px,0.8fr)_minmax(360px,1.8fr)_minmax(230px,0.9fr)]'
      : 'grid-cols-1'}"
    data-testid="disposicion-mapa"
  >
    {#if mostrarLista}
      <aside class="flex min-h-0 min-w-0 flex-col overflow-hidden border-r border-suave" data-testid="columna-companias">
        <Toasts embebido />
        <PersonnelPanel
          agrupacion="compania"
          {enfocado}
          onenfocar={enfocar}
          {antiguos}
          {esVertical}
        />
      </aside>
    {/if}

    <section class="flex min-h-0 min-w-0 flex-col overflow-hidden" data-testid="columna-mapa">
      <div class="m-2 flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-suave bg-superficie" data-testid="marco-mapa">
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
          limpio={true}
          {mostrarEtiquetas}
          seleccionando={seleccionMapa.destino !== null}
          onclicmapa={completarSeleccionMapa}
        />
        {#if servidor.demo}
          <div class="max-h-[45%] shrink-0 overflow-y-auto border-t border-suave bg-superficie">
            <button
              type="button"
              class="w-full px-3 py-2 text-left text-xs font-semibold text-accion hover:bg-superficie-alt"
              onclick={() => (simuladorAbierto = !simuladorAbierto)}
              aria-expanded={simuladorAbierto}
              data-testid="toggle-simulador"
            >
              {simuladorAbierto ? '▾ Ocultar simulador (datos simulados)' : '▸ Simulador de datos'}
            </button>
            {#if simuladorAbierto}
              <div class="px-2 pb-2"><BarraSimulador {enfocado} /></div>
            {/if}
          </div>
        {/if}
      </div>
    </section>

    {#if mostrarLista}
      <aside class="flex min-h-0 min-w-0 flex-col overflow-hidden border-l border-suave" data-testid="columna-personal">
        <PanelAlertas {enfocado} onenfocar={enfocar} oncentrar={centrarAlarma} />
        {#if enfocado}
          <div class="max-h-[34%] shrink-0 overflow-y-auto border-b border-suave p-2">
            {#if enfocado.startsWith('cuadrilla:')}
              <TarjetaCuadrilla clave={enfocado} oncerrar={() => (enfocado = null)} />
            {:else}
              <TarjetaInspeccion
                clave={enfocado}
                oncerrar={() => (enfocado = null)}
                oncentrar={(lat, lon) => mapaRef?.centrarEn(lat, lon)}
              />
            {/if}
          </div>
        {/if}
        <PersonnelPanel
          agrupacion="cuadrilla"
          {enfocado}
          onenfocar={enfocar}
          {antiguos}
          {esVertical}
        />
      </aside>
    {/if}
  </main>
  <OperationalFooter
    vista="operativa"
    mostrarListaActual={mostrarLista}
    controlesMapa={mapaRef}
    etiquetasMapa={mostrarEtiquetas}
    onalternaretiquetas={() => (mostrarEtiquetas = !mostrarEtiquetas)}
    haySatelite={mapas.zonas.some((z) => z.satelite)}
    vistaMapa={mapas.vista}
    oncambiarvista={cambiarVista}
  />
</div>
