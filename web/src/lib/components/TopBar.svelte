<script lang="ts">
  // Barra superior de 56 px (U2): franja de identidad (único uso del rojo institucional), incidente y
  // tiempo transcurrido, aviso de modo sombra (siempre visible, A2), contadores (D66), enlace
  // gateway–servidor (SIS-INT-03) o, si cae el SSE, el aviso aparte de SIS-INT-04 (A24), chip
  // "Activar sonido" (A20, D45), selector de paneles Mapa | Cuadrillas | RF y controles de
  // multipantalla (D89), Cerrar incidente (D49, A27), modo claro u oscuro y perfil.
  import { desbloquear, sonido } from '../audio.svelte';
  import { duracion, etiquetaPerfil, fechaHoraLocal } from '../formato';
  import { plataforma } from '../plataforma';
  import { abrirModal } from '../stores/modal.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { alternarListaManual, cambiarTema, fijarRolPantalla, sesion } from '../stores/sesion.svelte';
  import { contadores, incidente, salud } from '../vista';
  import AvisoModoSombra from './AvisoModoSombra.svelte';

  interface Props {
    oncambiarperfil: () => void;
    vista?: 'operativa' | 'cuadrillas' | 'rf';
    mostrarListaActual?: boolean;
  }
  let { oncambiarperfil, vista = 'operativa', mostrarListaActual = true }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const cuenta = $derived(contadores(servidor.entidades));
  const sinServidor = $derived(servidor.conexion === 'sin_conexion');
  const haceServidor = $derived(Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000)));
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto && sesion.rolPantalla === 'principal');
  const cierreBloqueado = $derived(cuenta.mayday > 0);
  const p2Activa = $derived(servidor.pantallasSecundarias > 0);
  const relojActual = $derived(fechaHoraLocal(reloj.ahora));

  function abrirVentanaP2(): void {
    const u = new URL(window.location.href);
    u.searchParams.set('pantalla', 'secundaria');
    window.open(u.toString(), 'lora_beacon_p2');
  }
</script>

<header class="h-[56px] w-full bg-superficie border-b border-suave flex items-center justify-between gap-1.5 pr-2.5 shrink-0 select-none z-20" data-testid="barra-superior">
  <div class="flex items-center h-full gap-2.5 min-w-0">
    <div
      class="w-2 h-full shrink-0 bg-institucional"
      style={servidor.cuerpo?.color_institucional ? `background-color: ${servidor.cuerpo.color_institucional}` : ''}
      title={servidor.cuerpo ? `${servidor.cuerpo.nombre} (${servidor.cuerpo.sigla})` : 'Identidad institucional'}
      data-testid="franja-institucional"
    ></div>
    <button
      type="button"
      class="px-2 py-1 rounded-md text-xs font-bold border border-suave bg-superficie-alt text-primario hover:border-accion cursor-pointer whitespace-nowrap shrink-0"
      title={servidor.cuerpo ? `${servidor.cuerpo.nombre} — Configurar Cuerpo / Importar Excel` : 'Configurar Cuerpo de Bomberos (.xlsx)'}
      onclick={() => abrirModal({ tipo: 'configurar_cuerpo' })}
      data-testid="boton-cuerpo"
    >
      {servidor.cuerpo ? servidor.cuerpo.sigla : 'Configurar Cuerpo'}
    </button>
    <div class="flex items-center gap-2 min-w-0">
      <span class="font-bold text-[15px] lg:text-[17px] tracking-tight truncate text-primario min-w-0" data-testid="nombre-incidente">{inc?.nombre ?? 'Sin incidente abierto'}</span>
      {#if inc}
        <span class="text-xs lg:text-sm font-medium text-secundario shrink-0 tabular-nums" title="Tiempo desde la apertura">{duracion(segundosDesde(inc.inicio))}</span>
        {#if inc.modo_sombra}<AvisoModoSombra />{/if}
      {/if}
      <span
        class="hidden lg:inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-superficie-alt border border-suave text-[11px] font-medium text-secundario tabular-nums shrink-0"
        title="Fecha y hora actual: {relojActual.fecha} {relojActual.hora}"
        data-testid="reloj-actual"
      >
        <span class="hidden xl:inline">{relojActual.fecha}</span>
        <span class="font-semibold text-primario">{relojActual.hora}</span>
      </span>
      {#if servidor.datosSimulados && !servidor.demo}
        <span
          class="px-2 py-0.5 rounded text-[11px] font-bold tracking-wide bg-alerta-fondo border border-alerta text-alerta-texto whitespace-nowrap shrink-0"
          data-testid="datos-simulados-barra"
        >
          DATOS SIMULADOS
        </span>
      {/if}
    </div>
  </div>

  <div class="flex items-center gap-1.5 shrink-0">
    <div class="hidden md:flex items-center gap-1 mr-0.5" data-testid="contadores">
      <span class="px-2 py-1 rounded text-xs font-semibold bg-ok-fondo text-ok-texto" data-testid="contador-ok" title="Beacons RF en estado OK">{cuenta.ok} OK</span>
      <span class="px-2 py-1 rounded text-xs font-semibold bg-superficie-alt text-primario border border-suave" data-testid="contador-alerta" title="Beacons RF en alerta">
        {cuenta.alerta} en alerta
      </span>
      {#if cuenta.mayday > 0}
        <span class="px-2 py-1 rounded text-xs font-bold bg-mayday text-sobre-mayday" data-testid="contador-mayday">{cuenta.mayday} mayday</span>
      {/if}
      {#if cuenta.sinEquipo > 0}
        <span
          class="px-2 py-1 rounded text-xs font-semibold bg-superficie-alt text-secundario border border-dashed border-fuerte/60"
          data-testid="contador-sin-equipo"
          title="Personal contabilizado sin wearable RF (dotación total: {cuenta.dotacionTotal})"
        >
          +{cuenta.sinEquipo} sin equipo · Total {cuenta.dotacionTotal}
        </span>
      {/if}
    </div>

    {#if sinServidor}
      <div
        class="px-2 py-1 rounded text-xs font-bold flex items-center gap-1 bg-alerta text-sobre-alerta border-2 border-alerta-texto"
        role="alert"
        data-testid="aviso-sin-servidor"
      >
        <svg class="w-3 h-3 shrink-0" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2 L14 14 M14 2 L2 14" stroke="currentColor" stroke-width="2.5" /></svg>
        Sin conexión con el servidor · hace {haceServidor} s
      </div>
    {:else if enlace?.conectado}
      <div class="px-2 py-1 rounded text-xs font-semibold flex items-center gap-1 bg-ok-fondo text-ok-texto" data-testid="enlace-gateway" title="Gateway conectado por USB">
        <span class="w-2 h-2 rounded-full bg-ok"></span>
        <span class="hidden 2xl:inline">Gateway conectado</span>
        <span class="2xl:hidden">GW OK</span>
      </div>
    {:else if enlace}
      <div
        class="px-2 py-1 rounded text-xs font-bold flex items-center gap-1 bg-alerta text-sobre-alerta border-2 border-alerta-texto"
        role="alert"
        data-testid="enlace-gateway"
      >
        <span aria-hidden="true">▲</span>
        Sin enlace con el gateway{#if enlace.desde}&nbsp;· hace {segundosDesde(enlace.desde)} s{/if}
      </div>
    {/if}

    {#if pedirSonido}
      <button
        type="button"
        class="h-9 px-2.5 rounded-lg text-xs font-bold border-2 border-alerta bg-alerta-fondo text-alerta-texto cursor-pointer whitespace-nowrap"
        onclick={desbloquear}
        data-testid="activar-sonido"
      >
        🔇 Activar sonido
      </button>
    {/if}

    {#if inc}
      {#if sesion.rolPantalla === 'secundaria'}
        <span class="px-2 py-1 rounded text-xs font-bold bg-superficie-alt text-accion border border-accion" data-testid="badge-pantalla-2">
          Pantalla 2
        </span>
        <button
          type="button"
          class="h-9 px-2.5 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
          onclick={() => fijarRolPantalla('principal')}
          data-testid="volver-pantalla-1"
        >
          ← Pantalla 1
        </button>
      {:else if p2Activa}
        <span class="px-2 py-1 rounded text-xs font-bold bg-ok-fondo text-ok-texto whitespace-nowrap" data-testid="badge-p2-activa">
          P2 activa
        </span>
        <button
          type="button"
          class="h-9 px-2.5 rounded-lg text-xs font-semibold border border-fuerte bg-superficie-alt text-primario hover:border-accion cursor-pointer whitespace-nowrap"
          onclick={() => alternarListaManual(mostrarListaActual)}
          data-testid="toggle-lista-manual"
        >
          {mostrarListaActual ? 'Ocultar lista' : sesion.listaManual === null ? 'Mostrar lista (auto)' : 'Mostrar lista'}
        </button>
      {:else}
        <div class="flex items-center gap-0.5 p-0.5 rounded-lg border border-suave bg-superficie-alt" role="navigation" aria-label="Paneles principales" data-testid="selector-paneles">
          <button
            type="button"
            class="h-8 px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap {vista === 'operativa'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'operativa')}
            data-testid="nav-mapa"
          >
            Mapa
          </button>
          <button
            type="button"
            class="h-8 px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap {vista === 'cuadrillas'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'cuadrillas')}
            data-testid="nav-cuadrillas"
          >
            Personal
          </button>
          <button
            type="button"
            class="h-8 px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap {vista === 'rf'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'rf')}
            aria-label="Vista Técnica RF"
            data-testid="nav-rf"
          >
            RF
          </button>
        </div>

        <div class="flex items-center gap-1">
          <button
            type="button"
            class="h-9 px-2 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
            onclick={() => fijarRolPantalla('secundaria')}
            title="Cambiar este equipo a Pantalla 2 (Personal y RF)"
            data-testid="pasar-pantalla-2"
          >
            P2
          </button>
          {#if plataforma.nombre === 'navegador'}
            <button
              type="button"
              class="h-9 px-2 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
              onclick={abrirVentanaP2}
              title="Abrir Pantalla 2 en otra ventana (Split Laptop)"
              aria-label="Abrir Pantalla 2 en otra ventana"
              data-testid="abrir-ventana-p2"
            >
              ↗
            </button>
          {/if}
        </div>
      {/if}

      <button
        type="button"
        class="h-9 px-2 rounded-lg text-xs font-semibold border border-fuerte bg-superficie text-primario hover:bg-superficie-alt cursor-pointer whitespace-nowrap disabled:opacity-45 disabled:cursor-not-allowed"
        disabled={cierreBloqueado}
        title={cierreBloqueado ? 'No se puede cerrar con maydays sin cerrar (D49)' : 'Cerrar incidente y exportar SCI 211 / 204'}
        aria-label="Cerrar incidente"
        onclick={() => abrirModal({ tipo: 'cerrar_incidente' })}
        data-testid="cerrar-incidente"
      >
        <span class="hidden 2xl:inline">Cerrar incidente</span><span class="2xl:hidden">Cerrar</span>
      </button>
    {/if}

    <button
      type="button"
      title="Alternar modo claro/oscuro de alto contraste"
      class="h-9 w-9 rounded-lg border border-suave bg-superficie-alt text-primario flex items-center justify-center cursor-pointer shrink-0"
      onclick={cambiarTema}
      data-testid="cambiar-tema"
    >
      {sesion.tema === 'light' ? '☾' : '☀'}
    </button>

    <button
      type="button"
      title="Cambiar perfil operativo"
      class="h-9 px-1.5 rounded-lg text-xs font-semibold text-secundario hover:text-primario cursor-pointer whitespace-nowrap"
      onclick={oncambiarperfil}
    >
      <span class="hidden lg:inline">Perfil:</span> <strong class="text-primario">{etiquetaPerfil(sesion.perfil)}</strong>
    </button>
  </div>
</header>
