<script lang="ts">
  // Raíz de la interfaz del CI: conecta con el servidor (GET /api/version + /api/estado + SSE),
  // elige la pantalla y maneja el sonido del mayday y la capa de tablet (D40).
  //
  // Pantallas (A4, SW-UI-07, SW-UI-08): sin perfil, la de perfil. Con perfil, el servidor decide:
  // con un incidente abierto, la operativa; sin él, el enlace previo, hasta que el operador pasa a
  // la operativa. Al recargar con un incidente abierto, directo a la operativa.
  // Si GET /api/version informa otro contrato B4, bloquea la operación con ActualizarApp (D40).
  import { onMount } from 'svelte';
  import type { EstadoAlarma } from './lib/api/tipos';
  import { beepCancelacion, desbloquear, detenerBucle, enBucle, iniciarBucle, sonido } from './lib/audio.svelte';
  import ModalActivo from './lib/components/ModalActivo.svelte';
  import PantallaConexionTablet from './lib/components/PantallaConexionTablet.svelte';
  import Toasts from './lib/components/Toasts.svelte';
  import { plataforma } from './lib/plataforma';
  import ActualizarApp from './lib/screens/ActualizarApp.svelte';
  import Closed from './lib/screens/Closed.svelte';
  import Cuadrillas from './lib/screens/Cuadrillas.svelte';
  import Operational from './lib/screens/Operational.svelte';
  import Prelink from './lib/screens/Prelink.svelte';
  import Profile from './lib/screens/Profile.svelte';
  import RF from './lib/screens/RF.svelte';
  import Secundaria from './lib/screens/Secundaria.svelte';
  import {
    conectar,
    limpiarIncompatibilidad,
    reconectar,
    servidor,
    sincronizarRolSSE,
  } from './lib/stores/servidor.svelte';
  import { limpiarCerrado, sesion } from './lib/stores/sesion.svelte';
  import { avisar } from './lib/stores/toasts.svelte';
  import { alarmasOrdenadas, incidente, salud } from './lib/vista';

  let mostrarConexionTablet = $state(plataforma.nombre === 'app' && !plataforma.urlGuardada());
  let mensajeConexionTablet = $state('');

  $effect(() => {
    document.documentElement.dataset.theme = sesion.tema;
  });

  async function iniciarTablet(): Promise<void> {
    void plataforma.mantenerPantallaEncendida(true);
    if (plataforma.audioSinGesto) desbloquear();

    const guardada = plataforma.urlGuardada();
    if (!guardada) {
      mostrarConexionTablet = true;
      return;
    }

    const ok = await conectar(sesion.rolPantalla);
    if (ok || servidor.versionIncompatible) return;

    // Si la última URL no respondió en el arranque, intentamos descubrimiento automático en la red.
    const descubierta = await plataforma.descubrirServidor(3500);
    if (descubierta && descubierta !== guardada) {
      plataforma.fijarUrlServidor(descubierta);
      const okNueva = await reconectar(sesion.rolPantalla);
      if (okNueva || servidor.versionIncompatible) return;
    }

    if (!servidor.cargado && !servidor.versionIncompatible) {
      mensajeConexionTablet = `No respondió el último servidor guardado (${guardada}).`;
      mostrarConexionTablet = true;
    }
  }

  onMount(() => {
    if (plataforma.nombre === 'app') {
      void iniciarTablet();
    } else {
      void conectar(sesion.rolPantalla);
    }
  });

  $effect(() => {
    sincronizarRolSSE(sesion.rolPantalla);
  });

  async function alConectarTablet(urlServidor: string): Promise<void> {
    plataforma.fijarUrlServidor(urlServidor);
    mensajeConexionTablet = '';
    mostrarConexionTablet = false;
    const ok = await reconectar(sesion.rolPantalla);
    if (!ok && !servidor.versionIncompatible) {
      mensajeConexionTablet = `No se pudo completar la conexión con ${urlServidor}.`;
      mostrarConexionTablet = true;
    }
  }

  function cambiarServidorDesdeBloqueo(): void {
    limpiarIncompatibilidad();
    mensajeConexionTablet = '';
    mostrarConexionTablet = true;
  }

  const inc = $derived(incidente(servidor.entidades));
  const pantalla = $derived.by(() => {
    if (servidor.versionIncompatible) return 'actualizar_app';
    if (plataforma.nombre === 'app' && !servidor.cargado && mostrarConexionTablet) return 'conexion_tablet';
    if (!sesion.perfil || sesion.pantalla === 'perfil') return 'perfil';
    if (!servidor.cargado) return 'cargando';
    if (sesion.pantalla === 'cerrado' && !inc && sesion.incidenteCerradoId !== null) return 'cerrado';
    if (inc && sesion.rolPantalla === 'secundaria') return 'secundaria';
    if (inc && sesion.pantalla === 'cuadrillas') return 'cuadrillas';
    if (inc && sesion.pantalla === 'rf') return 'rf';
    if (inc && (sesion.pantalla === 'operativa' || sesion.pantalla === 'cerrado')) return 'operativa';
    return 'enlace';
  });

  // D104: el pulso del servidor informa si el procesador de paquetes está activo.
  const procesadorDetenido = $derived(
    servidor.conexion === 'conectado' &&
      servidor.saludServidor?.procesador?.activo === false &&
      !['actualizar_app', 'conexion_tablet', 'perfil', 'cargando'].includes(pantalla),
  );

  // Sin incidente abierto se queda en el enlace previo (salvo en pantalla de incidente cerrado).
  $effect(() => {
    if (pantalla === 'enlace' && (sesion.pantalla === 'operativa' || sesion.pantalla === 'cuadrillas' || sesion.pantalla === 'rf')) {
      sesion.pantalla = 'enlace';
    }
  });

  // Si hay una Pantalla 2 activa, Pantalla 1 permanece bloqueada en el mapa principal (D89).
  $effect(() => {
    if (inc && sesion.rolPantalla === 'principal' && servidor.pantallasSecundarias > 0 && (sesion.pantalla === 'cuadrillas' || sesion.pantalla === 'rf')) {
      sesion.pantalla = 'operativa';
    }
  });

  // --- Sonido del mayday (SW-UI-09, D45, D89, D100) -----------------------------------------
  // Redundancia sonora total (D100): tanto Pantalla 1 como Pantalla 2 reproducen la alarma ante
  // todo mayday activo hasta que un operador pulse "Reconocer".
  let previos = new Map<number, EstadoAlarma>();
  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  $effect(() => {
    const activas = alarmas.filter((a) => a.estado === 'activa');
    const nueva = activas.some((a) => previos.get(a.id) !== 'activa');
    const cancelada = alarmas.some((a) => a.estado === 'cancelada' && previos.has(a.id) && previos.get(a.id) !== 'cancelada');
    if (sonido.desbloqueado) {
      if (cancelada) beepCancelacion();
      if (activas.length === 0) detenerBucle();
      else if (nueva || !enBucle()) iniciarBucle();
    }
    previos = new Map(alarmas.map((a) => [a.id, a.estado]));
  });

  // SIS-INT-03: toast al perder y al recuperar el enlace con el gateway (como la maqueta), además
  // del aviso fijo de la barra y de la columna del mapa. Solo en los cambios, no al cargar.
  let gatewayPrevio: boolean | null = null;
  $effect(() => {
    const e = salud(servidor.entidades);
    const conectado = e && e.fuente !== null ? e.conectado : null;
    if (gatewayPrevio !== null && conectado !== null && conectado !== gatewayPrevio) {
      if (conectado) avisar('Enlace USB con el gateway restablecido.', 'ok');
      else avisar('Pérdida de conexión USB con el gateway detectada.', 'warn');
    }
    gatewayPrevio = conectado;
  });

  // D45: "hasta el primer toque". Cualquier toque o tecla con un perfil elegido habilita el audio.
  function primerToque(): void {
    if (sesion.perfil && !sonido.desbloqueado && !plataforma.audioSinGesto) desbloquear();
  }

  function cambiarPerfil(): void {
    limpiarCerrado('perfil');
  }
</script>

<svelte:window onpointerdown={primerToque} onkeydown={primerToque} />

{#if pantalla === 'actualizar_app'}
  <ActualizarApp
    onreintentar={() => void reconectar(sesion.rolPantalla)}
    oncambiarservidor={plataforma.nombre === 'app' ? cambiarServidorDesdeBloqueo : undefined}
  />
{:else if pantalla === 'conexion_tablet'}
  <PantallaConexionTablet mensajeInicial={mensajeConexionTablet} onconectado={(u) => void alConectarTablet(u)} />
{:else if pantalla === 'perfil'}
  <Profile />
{:else if pantalla === 'cargando'}
  <div class="min-h-screen flex flex-col bg-lienzo">
    <div class="h-2 w-full bg-institucional"></div>
    <main class="flex-1 flex items-center justify-center p-4 text-sm font-semibold text-secundario" data-testid="cargando">
      {servidor.conexion === 'sin_conexion' ? 'Sin conexión con el servidor local. Reintentando…' : 'Verificando la conexión con el servidor y los nodos…'}
    </main>
  </div>
{:else if pantalla === 'cerrado' && sesion.incidenteCerradoId !== null}
  <Closed
    incidenteId={sesion.incidenteCerradoId}
    oncambiarperfil={cambiarPerfil}
    onnuevoincidente={() => limpiarCerrado('enlace')}
  />
{:else if pantalla === 'enlace'}
  <Prelink
    oncambiarperfil={cambiarPerfil}
    oniniciar={() => (sesion.pantalla = sesion.perfil === 'operador_rf' ? 'rf' : 'operativa')}
  />
{:else if pantalla === 'secundaria'}
  <Secundaria oncambiarperfil={cambiarPerfil} />
{:else if pantalla === 'cuadrillas'}
  <Cuadrillas oncambiarperfil={cambiarPerfil} />
{:else if pantalla === 'rf'}
  <RF oncambiarperfil={cambiarPerfil} />
{:else}
  <Operational oncambiarperfil={cambiarPerfil} />
{/if}

{#if procesadorDetenido}
  <!-- D104: fijo, visible y sin sonido mientras el servidor no procese paquetes. No bloquea los toques. -->
  <div class="fixed top-0 inset-x-0 z-[60] flex justify-center pointer-events-none px-2">
    <div
      class="mt-1 max-w-3xl px-4 py-2 rounded-lg border-2 border-alerta-texto bg-alerta-fondo text-alerta-texto text-sm shadow-lg"
      role="alert"
      data-testid="banner-contabilidad-detenida"
    >
      <strong class="tracking-wide">CONTABILIDAD DETENIDA</strong>
      · el servidor no está procesando los paquetes de los nodos: los estados y los maydays en pantalla no se actualizan.
    </div>
  </div>
{/if}

<ModalActivo />
{#if pantalla !== 'operativa'}
  <Toasts />
{/if}
