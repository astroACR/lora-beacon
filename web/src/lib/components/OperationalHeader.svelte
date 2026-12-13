<script lang="ts">
  import { desbloquear, sonido } from '../audio.svelte';
  import { operar, textoError } from '../acciones';
  import { duracion } from '../formato';
  import { plataforma } from '../plataforma';
  import { abrirModal } from '../stores/modal.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { contadores, incidente, salud } from '../vista';
  import AvisoModoSombra from './AvisoModoSombra.svelte';

  interface Props {
    oncambiarperfil: () => void;
    seleccionando: boolean;
    oncancelarseleccion: () => void;
  }
  let { oncambiarperfil, seleccionando, oncancelarseleccion }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const cuenta = $derived(contadores(servidor.entidades));
  const sinServidor = $derived(servidor.conexion === 'sin_conexion');
  const haceServidor = $derived(Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000)));
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto && sesion.rolPantalla === 'principal');
  const fechaCompleta = $derived(
    new Intl.DateTimeFormat('es-CL', {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      timeZone: 'America/Santiago',
    }).format(new Date(reloj.ahora)).replace(',', ''),
  );
  const horaCompleta = $derived(
    new Intl.DateTimeFormat('es-CL', {
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23',
      timeZone: 'America/Santiago',
    }).format(new Date(reloj.ahora)),
  );
  const perfilCorto = $derived(
    sesion.perfil === 'ci' ? 'CI' : sesion.perfil === 'ayudante_general' ? 'AG' : sesion.perfil === 'operador_rf' ? 'ORF' : '—',
  );
  let nombrePendiente = $state('');
  let guardandoNombre = $state(false);

  async function asignarNombre(): Promise<void> {
    const nombre = nombrePendiente.trim();
    if (!inc || !nombre || guardandoNombre || inc.nombre.trim()) return;
    guardandoNombre = true;
    try {
      await operar('PATCH', `/api/incidentes/${inc.id}`, { nombre });
      avisar('Nombre del incidente asignado.', 'ok');
      nombrePendiente = '';
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      guardandoNombre = false;
    }
  }
</script>

<header
  class="z-20 flex min-h-[76px] shrink-0 flex-wrap items-center gap-2 border-b border-suave bg-superficie px-3 py-2"
  data-testid="barra-superior"
>
  <div class="flex min-w-[130px] shrink-0 items-center gap-2 border-r border-suave pr-3">
    <div
      class="h-10 w-1.5 shrink-0 rounded-full bg-institucional"
      style={servidor.cuerpo?.color_institucional ? `background-color: ${servidor.cuerpo.color_institucional}` : ''}
      title={servidor.cuerpo ? `${servidor.cuerpo.nombre} (${servidor.cuerpo.sigla})` : 'Identidad institucional'}
      data-testid="franja-institucional"
    ></div>
    <div class="min-w-0">
      <span class="block text-[10px] font-semibold uppercase tracking-wide text-secundario">Perfil de ingreso</span>
      <button
        type="button"
        class="truncate text-sm font-bold text-primario hover:text-accion"
        onclick={oncambiarperfil}
        title="Cambiar perfil operativo"
        data-testid="perfil-operativo"
      >
        {perfilCorto}
      </button>
    </div>
  </div>

  <button
    type="button"
    class="h-8 shrink-0 rounded-md border border-suave bg-superficie-alt px-2 text-xs font-bold text-primario hover:border-accion"
    title={servidor.cuerpo ? `${servidor.cuerpo.nombre} — Configurar Cuerpo / Importar Excel` : 'Configurar Cuerpo de Bomberos (.xlsx)'}
    onclick={() => abrirModal({ tipo: 'configurar_cuerpo' })}
    data-testid="boton-cuerpo"
  >
    {servidor.cuerpo ? servidor.cuerpo.sigla : 'Cuerpo'}
  </button>

  <section class="min-w-[170px] flex-1 border-r border-suave px-2" aria-label="Nombre del incidente">
    {#if inc?.nombre.trim()}
      <div class="text-[10px] font-semibold uppercase tracking-wide text-secundario">Nombre del incidente</div>
      <div class="flex min-w-0 items-center gap-2">
        <strong class="truncate text-sm text-primario" data-testid="nombre-incidente">{inc.nombre}</strong>
        {#if inc.modo_sombra}<AvisoModoSombra />{/if}
        <span class="shrink-0 text-[11px] tabular-nums text-secundario" data-testid="duracion-incidente">
          {duracion(segundosDesde(inc.inicio))}
        </span>
      </div>
    {:else if inc}
      <form
        class="flex min-w-0 flex-col gap-1"
        onsubmit={(e) => {
          e.preventDefault();
          void asignarNombre();
        }}
        data-testid="form-nombre-incidente"
      >
        <label class="text-[10px] font-semibold uppercase tracking-wide text-secundario" for="nombre-incidente-pendiente">
          Nombre del incidente · pendiente
        </label>
        <div class="flex min-w-0 items-center gap-1.5">
          <input
            id="nombre-incidente-pendiente"
            class="campo h-8 min-w-0 flex-1 py-1 text-xs"
            placeholder="Asigna un nombre una vez"
            autocomplete="off"
            bind:value={nombrePendiente}
            disabled={guardandoNombre}
          />
          <button
            type="submit"
            class="h-8 shrink-0 rounded-md bg-accion px-2 text-xs font-bold text-sobre-accion disabled:cursor-not-allowed disabled:opacity-50"
            disabled={guardandoNombre || !nombrePendiente.trim()}
            data-testid="guardar-nombre-incidente"
          >
            Guardar
          </button>
        </div>
        <div class="flex items-center gap-2">
          {#if inc.modo_sombra}<AvisoModoSombra />{/if}
          <span class="text-[11px] tabular-nums text-secundario" data-testid="duracion-incidente">
            {duracion(segundosDesde(inc.inicio))}
          </span>
        </div>
      </form>
    {/if}
  </section>

  <div
    class="min-w-[155px] shrink-0 border-r border-suave px-3 text-center"
    title="Fecha y hora actual"
    data-testid="reloj-incidente"
  >
    <div class="text-xs font-semibold capitalize text-secundario">{fechaCompleta}</div>
    <strong class="text-lg font-bold tabular-nums text-primario" data-testid="reloj-actual">
      {horaCompleta}
    </strong>
  </div>

  <div class="flex min-w-fit flex-1 items-center gap-2">
    {#if seleccionando}
      <div class="flex items-center gap-2 rounded-lg border border-accion bg-accion/10 px-2 py-1 text-xs font-semibold text-primario" role="status" data-testid="aviso-seleccion-mapa">
        Marca una posición en el mapa
        <button type="button" class="underline" onclick={oncancelarseleccion}>Cancelar</button>
      </div>
    {/if}
  </div>

  <div class="flex shrink-0 items-center gap-1.5">
    {#if servidor.datosSimulados && !servidor.demo}
      <span class="chip-barra font-bold tracking-wide bg-alerta-fondo border-alerta text-alerta-texto" data-testid="datos-simulados-barra">
        DATOS SIMULADOS
      </span>
    {/if}
    <span class="hidden items-center gap-1 text-[11px] font-semibold text-secundario xl:flex" data-testid="contadores">
      <span class="text-ok-texto">{cuenta.ok} OK</span>
      <span>· {cuenta.alerta} alerta</span>
      {#if cuenta.mayday > 0}<span class="text-mayday-texto">· {cuenta.mayday} mayday</span>{/if}
    </span>
    {#if sinServidor}
      <span class="chip-barra font-bold bg-alerta text-sobre-alerta" role="alert" data-testid="aviso-sin-servidor">
        Sin conexión con el servidor · {haceServidor} s
      </span>
      <span class="chip-barra border-alerta bg-alerta-fondo font-semibold text-alerta-texto" data-testid="datos-antiguos">
        Datos antiguos
      </span>
    {:else if enlace?.conectado}
      <span class="chip-barra bg-ok-fondo text-ok-texto border-ok/35" data-testid="enlace-gateway">Gateway OK</span>
    {:else if enlace}
      <span class="chip-barra font-bold bg-alerta text-sobre-alerta" role="alert" data-testid="enlace-gateway">
        Sin enlace con gateway{#if enlace.desde}&nbsp;· {segundosDesde(enlace.desde)} s{/if}
      </span>
    {/if}
    {#if pedirSonido}
      <button
        type="button"
        class="h-8 rounded-lg border border-alerta bg-alerta-fondo px-2 text-xs font-bold text-alerta-texto"
        onclick={desbloquear}
        data-testid="activar-sonido"
      >
        🔇 Activar sonido
      </button>
    {/if}
  </div>
</header>
