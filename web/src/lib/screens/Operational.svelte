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
  import { edad } from '../formato';
  import Mapa, { type Marcador, type Rastro } from '../map/Mapa.svelte';
  import { cargarMapas } from '../stores/mapas.svelte';
  import { abrirModal } from '../stores/modal.svelte';
  import { agregarPosiciones, cargarRastros, rastros, visibles } from '../stores/rastros.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { bomberos, incidente, nodos } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  let enfocado = $state<string | null>(null);
  const antiguos = $derived(servidor.conexion === 'sin_conexion');

  const marcadores = $derived.by(() => {
    const r: Marcador[] = [];
    for (const n of nodos(servidor.entidades, 'infra')) {
      if (!n.posicion) continue;
      const gw = n.tipo_dispositivo === 'gateway';
      const energia = n.alimentacion_externa ? 'ext.' : n.bat_pct === null ? '—' : `${n.bat_pct}%`;
      r.push({
        clave: `infra:${n.dispositivo_id}`,
        clase: gw ? 'gateway' : 'repetidor',
        estado: n.estado,
        etiqueta: gw ? 'Puesto de Mando' : `${n.dispositivo_id} (${energia})`,
        lat: n.posicion.lat,
        lon: n.posicion.lon,
        utm: n.posicion.utm,
      });
    }
    for (const b of bomberos(servidor.entidades)) {
      if (!b.posicion) continue;
      const sufijo = b.estado === 'sin_reporte' ? ` (${edad(segundosDesde(b.ultimo_contacto))})` : '';
      r.push({ clave: `bombero:${b.bombero_id}`, clase: 'bombero', estado: b.estado, etiqueta: b.nombre + sufijo, ...b.posicion });
    }
    for (const n of nodos(servidor.entidades, 'sin_enlazar')) {
      if (!n.posicion) continue;
      r.push({ clave: `sin_enlazar:${n.dispositivo_id}`, clase: 'sin_enlazar', estado: n.estado, etiqueta: `${n.dispositivo_id} (sin enlazar)`, ...n.posicion });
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
    enfocado = enfocado === clave ? null : clave;
  }

  // Si el nodo enfocado desaparece (desenlace, identificación), se cierra la tarjeta.
  $effect(() => {
    if (enfocado && !(enfocado in servidor.entidades)) enfocado = null;
  });
</script>

<div class="flex flex-col bg-lienzo min-h-screen lg:h-screen lg:overflow-hidden" data-testid="pantalla-operativa">
  <TopBar {oncambiarperfil} />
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
      >
        {#snippet derecha()}<SelectorIncidente />{/snippet}
        {#snippet superpuesto()}
          <div class="flex flex-wrap gap-2">
            {#if servidor.demo}
              <span class="px-2.5 py-1 rounded-lg text-xs font-bold tracking-wide bg-superficie border-2 border-fuerte text-primario" data-testid="datos-simulados">
                DATOS SIMULADOS
              </span>
            {/if}
            {#if antiguos}
              <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-alerta-fondo border-2 border-alerta text-alerta-texto" data-testid="datos-antiguos">
                Datos antiguos · último dato del servidor hace {Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000))} s
              </span>
            {/if}
          </div>
        {/snippet}
        {#snippet tarjeta()}
          {#if enfocado?.startsWith('cuadrilla:')}
            <TarjetaCuadrilla clave={enfocado} oncerrar={() => (enfocado = null)} />
          {:else if enfocado}
            <TarjetaInspeccion clave={enfocado} oncerrar={() => (enfocado = null)} />
          {/if}
          <!-- D78: "Armar cuadrilla" va en la columna del mapa y abre el modal de selección. -->
          <button
            type="button"
            class="absolute bottom-3 right-3 z-10 btn-base btn-primario px-4 shadow-lg"
            onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [] })}
            data-testid="armar-cuadrilla"
          >
            + Armar cuadrilla
          </button>
        {/snippet}
      </Mapa>
      {#if servidor.demo}<BarraSimulador {enfocado} />{/if}
    </div>
    <PersonnelPanel {enfocado} onenfocar={enfocar} {antiguos} />
  </main>
</div>
