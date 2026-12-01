<script lang="ts">
  // Pantalla 3: vista operativa, tablero partido a 1280 × 800 (SIS-UI-01, D34). Columna izquierda:
  // banners de mayday (sobre el mapa, no a todo el ancho, para que la lista de 480 px quede entera)
  // y el mapa provisional con la grilla UTM. Columna derecha: la lista de personal.
  // P4 es de lectura: las acciones llegan en P5; la vista RF y el cierre, en P7.
  import PersonnelPanel from '../components/PersonnelPanel.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import TarjetaInspeccion from '../components/TarjetaInspeccion.svelte';
  import TopBar from '../components/TopBar.svelte';
  import { edad } from '../formato';
  import MapaGrilla, { type Marcador } from '../map/MapaGrilla.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { bomberos, nodos } from '../vista';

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
        utm: n.posicion.utm,
      });
    }
    for (const b of bomberos(servidor.entidades)) {
      if (!b.posicion) continue;
      const sufijo = b.estado === 'sin_reporte' ? ` (${edad(segundosDesde(b.ultimo_contacto))})` : '';
      r.push({ clave: `bombero:${b.bombero_id}`, clase: 'bombero', estado: b.estado, etiqueta: b.nombre + sufijo, utm: b.posicion.utm });
    }
    for (const n of nodos(servidor.entidades, 'sin_enlazar')) {
      if (!n.posicion) continue;
      r.push({ clave: `sin_enlazar:${n.dispositivo_id}`, clase: 'sin_enlazar', estado: n.estado, etiqueta: `${n.dispositivo_id} (sin enlazar)`, utm: n.posicion.utm });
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
        utm: n.posicion.utm,
      });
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
      <MapaGrilla {marcadores} {zona} {enfocado} onenfocar={enfocar} {antiguos}>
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
          {#if enfocado}<TarjetaInspeccion clave={enfocado} oncerrar={() => (enfocado = null)} />{/if}
        {/snippet}
      </MapaGrilla>
    </div>
    <PersonnelPanel {enfocado} onenfocar={enfocar} {antiguos} />
  </main>
</div>
