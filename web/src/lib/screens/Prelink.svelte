<script lang="ts">
  // Pantalla 2: apertura del incidente y enlace previo obligatorio (SW-UI-07, D32), camino a la
  // vista operativa. Se enlazan solo los equipos que se activarán, sin exigir N_bomberos.
  // * A3: el modo sombra es un atributo del incidente al abrirlo; después no se cambia.
  // * T_zona no tiene valor por defecto (tabla 4.1): el CI lo elige; las opciones vienen de
  //   config/parametros.toml.
  // * A22: batería, reporte y clave del gateway son avisos que calcula el servidor (SIS-CON-07,
  //   SW-INT-03). No impiden el enlace ni el inicio de la operación (D32).
  // * Reasignar un equipo ya enlazado exige confirmación: es un desenlace por error de enlace (D68).
  // * P5: "Quitar" (desenlazar con motivo, D63, D68), "Cambiar equipo" (D63) y "Armar cuadrilla"
  //   (el mismo modal de la vista operativa). A26: los maydays se ven también aquí.
  import { accion, ErrorApi } from '../api/cliente';
  import type { AvisoEnlace, Bombero } from '../api/tipos';
  import { desbloquear, sonido } from '../audio.svelte';
  import AvisoModoSombra from '../components/AvisoModoSombra.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import { edad, etiquetaPerfil, horaServidor, horasMin } from '../formato';
  import { plataforma } from '../plataforma';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { abrirModal } from '../stores/modal.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas, incidente, salud } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
    oniniciar: () => void;
  }
  let { oncambiarperfil, oniniciar }: Props = $props();

  const TIPOS = [
    { id: 'forestal', texto: 'Forestal (V1)' },
    { id: 'entrenamiento', texto: 'Entrenamiento' },
  ];

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const enlazados = $derived(bomberos(servidor.entidades));
  const nombresCuadrilla = $derived(new Map(cuadrillas(servidor.entidades).map((c) => [c.id, c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre])));
  const listos = $derived(enlazados.filter((b) => b.avisos_enlace.length === 0).length);
  const conAvisos = $derived(enlazados.length - listos);
  const opcionesTZona = $derived(servidor.parametros?.t_zona_opciones_min ?? []);
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto);

  // 1. Incidente
  let nombre = $state('');
  let tipo = $state('forestal');
  let tZona = $state('');
  let modoSombra = $state(true);
  let abriendo = $state(false);
  const puedeAbrir = $derived(nombre.trim() !== '' && tZona !== '' && !abriendo);

  // 2. Enlace
  let codigo = $state('');
  let nombreBombero = $state('');
  let enlazando = $state(false);
  let campoCodigo = $state<HTMLInputElement | null>(null);
  type Aviso = { condiciones?: string[]; cuadrilla?: string | null; desplegado_desde?: string | null; ultimo_contacto?: string | null };
  let reasignar = $state<{ dispositivo_id: string; nombre: string; mensaje: string; aviso: Aviso | null } | null>(null);
  const puedeEnlazar = $derived(inc !== null && codigo.trim() !== '' && nombreBombero.trim() !== '' && !enlazando);

  function textoAviso(a: AvisoEnlace, b?: Bombero): string {
    switch (a) {
      case 'sin_reporte':
        return b?.ultimo_contacto ? `Sin reporte (último contacto hace ${edad(segundosDesde(b.ultimo_contacto))})` : 'Sin reporte: aún no envía paquetes';
      case 'bateria_baja':
        return b?.bat_pct != null ? `Batería baja (${b.bat_pct}% < B_baja ${servidor.parametros?.b_baja_pct ?? ''}%)` : 'Batería baja';
      case 'sin_clave_gateway':
        return 'Sin clave del gateway';
      case 'clave_gateway_sin_informar':
        return 'Clave del gateway sin informar';
    }
  }

  function mensajeError(e: unknown, equipo = ''): string {
    if (!(e instanceof ErrorApi)) return 'No se pudo contactar al servidor local.';
    switch (e.codigo) {
      case 'equipo_desconocido':
        return `El equipo ${equipo} no está registrado. Revisa la etiqueta impresa en la carcasa.`;
      case 'mayday_abierto':
        return `${equipo} tiene un mayday sin cerrar: ciérralo con "Emergencia superada" antes de reasignarlo.`;
      default:
        return e.message;
    }
  }

  async function abrir(): Promise<void> {
    if (!sesion.perfil || !puedeAbrir) return;
    desbloquear();
    abriendo = true;
    try {
      await accion(sesion.perfil, 'POST', '/api/incidentes', {
        nombre: nombre.trim(),
        tipo,
        modo_sombra: modoSombra,
        t_zona_min: Number(tZona),
      });
      avisar('Incidente abierto. Enlaza los wearables que se activarán.', 'ok');
    } catch (e) {
      avisar(mensajeError(e), 'danger');
    } finally {
      abriendo = false;
    }
  }

  async function enlazar(confirmarReasignacion = false): Promise<void> {
    if (!sesion.perfil) return;
    const dispositivo_id = (confirmarReasignacion && reasignar ? reasignar.dispositivo_id : codigo).trim().toUpperCase();
    const nombreNuevo = (confirmarReasignacion && reasignar ? reasignar.nombre : nombreBombero).trim();
    if (!dispositivo_id || !nombreNuevo) return;
    enlazando = true;
    try {
      const r = await accion<{ avisos: AvisoEnlace[] }>(sesion.perfil, 'POST', '/api/enlaces', {
        dispositivo_id,
        nombre: nombreNuevo,
        reasignar: confirmarReasignacion,
      });
      if (r.avisos.length) avisar(`${dispositivo_id} enlazado con ${nombreNuevo}. Revisa: ${r.avisos.map((a) => textoAviso(a)).join(', ')}.`, 'warn');
      else avisar(`${dispositivo_id} enlazado con ${nombreNuevo}: batería y clave OK.`, 'ok');
      codigo = '';
      nombreBombero = '';
      reasignar = null;
      campoCodigo?.focus();
    } catch (e) {
      if (e instanceof ErrorApi && e.codigo === 'equipo_asignado') {
        reasignar = { dispositivo_id, nombre: nombreNuevo, mensaje: e.message, aviso: (e.detalle.aviso as Aviso | null) ?? null };
      } else {
        avisar(mensajeError(e, dispositivo_id), e instanceof ErrorApi && e.codigo === 'equipo_desconocido' ? 'warn' : 'danger');
      }
    } finally {
      enlazando = false;
    }
  }
</script>

<div class="min-h-screen flex flex-col bg-lienzo">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <header class="h-[56px] bg-superficie border-b border-suave px-4 flex items-center justify-between gap-3">
    <div class="flex items-center gap-3 min-w-0">
      <button type="button" class="text-sm font-semibold text-secundario hover:text-primario cursor-pointer shrink-0" onclick={oncambiarperfil}>← Cambiar perfil</button>
      <span class="text-suave">|</span>
      <span class="font-bold text-primario truncate">Apertura de Incidente y Enlace Previo Obligatorio</span>
      {#if inc?.modo_sombra}<AvisoModoSombra />{/if}
      {#if servidor.datosSimulados || servidor.demo}
        <span
          class="px-2 py-0.5 rounded text-[11px] font-bold tracking-wide bg-alerta-fondo border border-alerta text-alerta-texto whitespace-nowrap shrink-0"
          data-testid="datos-simulados"
        >
          DATOS SIMULADOS
        </span>
      {/if}
    </div>
    <div class="flex items-center gap-2 shrink-0">
      {#if pedirSonido}
        <button
          type="button"
          class="h-9 px-3 rounded-lg text-xs font-bold border-2 border-alerta bg-alerta-fondo text-alerta-texto cursor-pointer"
          onclick={desbloquear}
          data-testid="activar-sonido"
        >
          🔇 Activar sonido
        </button>
      {/if}
      <span class="text-xs font-semibold text-secundario">Perfil activo: <strong class="text-primario">{etiquetaPerfil(sesion.perfil)}</strong></span>
    </div>
  </header>

  <div class="max-w-5xl w-full mx-auto px-2 sm:px-4"><PilaMayday /></div>

  <main class="flex-1 max-w-5xl w-full mx-auto p-4 sm:p-6 space-y-5" data-testid="pantalla-enlace">
    <!-- 1. Incidente -->
    <section class="bg-superficie border border-suave rounded-xl p-4 sm:p-5">
      <h2 class="text-base font-bold text-primario mb-3">1. Configuración del Incidente (V1 Forestal)</h2>
      {#if inc}
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4" data-testid="incidente-abierto">
          <div>
            <div class="text-xs font-semibold text-secundario mb-1">Incidente abierto a las {horaServidor(inc.inicio)}</div>
            <div class="font-bold text-primario">{inc.nombre}</div>
            <div class="text-xs text-secundario capitalize">{inc.tipo_incidente}</div>
          </div>
          <div>
            <div class="text-xs font-semibold text-secundario mb-1">Alerta de rotación (T_zona)</div>
            <div class="font-bold text-primario">{horasMin(inc.t_zona_min)} ({inc.t_zona_min} min)</div>
            <div class="mt-1">
              {#if inc.modo_sombra}<AvisoModoSombra />{:else}<span class="text-xs font-semibold text-secundario">Sin modo sombra</span>{/if}
            </div>
          </div>
          {@render gateway()}
        </div>
      {:else}
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold text-secundario mb-1" for="inc-nombre">Nombre / Sector del incidente</label>
            <input id="inc-nombre" type="text" class="campo" bind:value={nombre} placeholder="Ej. Forestal · Sector cerro norte" autocomplete="off" />
          </div>
          <div>
            <label class="block text-xs font-semibold text-secundario mb-1" for="inc-tipo">Tipo</label>
            <select id="inc-tipo" class="campo" bind:value={tipo}>
              {#each TIPOS as t (t.id)}<option value={t.id}>{t.texto}</option>{/each}
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold text-secundario mb-1" for="inc-tzona">Alerta de rotación (T_zona)</label>
            <select id="inc-tzona" class="campo" bind:value={tZona}>
              <option value="" disabled>Elige el tiempo…</option>
              {#each opcionesTZona as m (m)}<option value={String(m)}>{horasMin(m)} ({m} min)</option>{/each}
            </select>
          </div>
          <div class="flex flex-col justify-end">
            <label class="inline-flex items-center gap-2 min-h-[44px] text-sm font-semibold text-primario cursor-pointer">
              <input type="checkbox" class="w-4 h-4 accent-accion" bind:checked={modoSombra} data-testid="modo-sombra-check" />
              Operar en modo sombra (SIS-SEG-01)
            </label>
            <span class="text-[11px] text-secundario">Se fija al abrir y no cambia durante el incidente.</span>
          </div>
          {@render gateway()}
        </div>
        <div class="flex justify-end mt-4">
          <button type="button" class="btn-base btn-primario px-6" disabled={!puedeAbrir} onclick={abrir} data-testid="abrir-incidente">
            {abriendo ? 'Abriendo…' : 'Abrir incidente'}
          </button>
        </div>
      {/if}
    </section>

    <!-- 2. Enlace -->
    <section class="bg-superficie border border-suave rounded-xl p-4 sm:p-5 {inc ? '' : 'opacity-60'}">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h2 class="text-base font-bold text-primario">2. Enlace de Wearables por Código de Equipo</h2>
          <p class="text-xs text-secundario">
            Se enlazan solo los equipos que se activarán. Verifica batería (&gt; {servidor.parametros?.b_baja_pct ?? ''}%) y clave del gateway antes de desplegar.
          </p>
        </div>
        <button
          type="button"
          class="btn-base btn-secundario text-sm"
          disabled={enlazados.length === 0}
          onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [] })}
          data-testid="armar-cuadrilla-enlace"
        >
          Armar cuadrilla
        </button>
      </div>

      <form
        class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 mb-4 p-3 rounded-lg bg-superficie-alt border border-suave"
        onsubmit={(e) => {
          e.preventDefault();
          void enlazar();
        }}
      >
        <input
          type="text"
          class="campo"
          placeholder="Código (ej. LB-08)"
          bind:value={codigo}
          bind:this={campoCodigo}
          disabled={!inc}
          autocomplete="off"
          aria-label="Código del equipo"
          data-testid="enlace-codigo"
        />
        <input
          type="text"
          class="campo"
          placeholder="Nombre bombero (texto libre)"
          bind:value={nombreBombero}
          disabled={!inc}
          autocomplete="off"
          aria-label="Nombre del bombero"
          data-testid="enlace-nombre"
        />
        <button type="submit" class="btn-base btn-primario w-full" disabled={!puedeEnlazar} data-testid="enlazar">+ Enlazar equipo</button>
      </form>

      {#if reasignar}
        <div class="mb-4 p-3 rounded-lg border-2 border-alerta bg-alerta-fondo text-alerta-texto text-sm space-y-2" role="alertdialog" data-testid="confirmar-reasignar">
          <p class="font-bold">{reasignar.mensaje}</p>
          <p class="text-xs">
            Reasignarlo a <strong>{reasignar.nombre}</strong> saca a la persona anterior de la lista y de su cuadrilla (error de enlace).
            {#if reasignar.aviso?.condiciones?.includes('cuadrilla_desplegada')}
              Está en la cuadrilla {reasignar.aviso.cuadrilla ?? ''}, desplegada desde las {horaServidor(reasignar.aviso.desplegado_desde)}.
            {/if}
            {#if reasignar.aviso?.condiciones?.includes('sin_reporte')}
              Está sin reporte{reasignar.aviso.ultimo_contacto ? ` (último contacto ${horaServidor(reasignar.aviso.ultimo_contacto)})` : ''}.
            {/if}
          </p>
          <div class="flex gap-2 justify-end">
            <button type="button" class="btn-base btn-secundario" onclick={() => (reasignar = null)}>Cancelar</button>
            <button type="button" class="btn-base btn-primario" disabled={enlazando} onclick={() => enlazar(true)} data-testid="reasignar">
              Reasignar a {reasignar.nombre}
            </button>
          </div>
        </div>
      {/if}

      {#if enlazados.length}
        <div class="divide-y divide-suave border border-suave rounded-lg overflow-hidden" data-testid="lista-enlazados">
          {#each enlazados as b (b.bombero_id)}
            <div class="p-3 flex flex-wrap items-center justify-between gap-3 bg-superficie" data-testid="enlazado" data-equipo={b.dispositivo_id}>
              <div class="flex items-center gap-3">
                <span class="px-2.5 py-1 rounded font-mono text-xs font-bold bg-superficie-alt text-primario border border-suave">{b.dispositivo_id}</span>
                <div>
                  <div class="font-bold text-sm text-primario">{b.nombre}</div>
                  <div class="text-xs text-secundario">{(b.cuadrilla_id !== null && nombresCuadrilla.get(b.cuadrilla_id)) || 'Sin asignar · en PM'}</div>
                </div>
              </div>
              <div class="flex flex-wrap items-center gap-2">
                {#if b.avisos_enlace.length === 0}
                  <span class="px-2.5 py-1 rounded text-xs font-semibold bg-ok-fondo text-ok-texto">
                    ✓ {b.bat_pct !== null ? `Batería ${b.bat_pct}% y clave OK` : 'Clave OK'}
                  </span>
                {:else}
                  {#each b.avisos_enlace as a (a)}
                    <span class="px-2.5 py-1 rounded text-xs font-semibold bg-alerta-fondo text-alerta-texto border border-alerta" data-aviso={a}>⚠ {textoAviso(a, b)}</span>
                  {/each}
                  <button
                    type="button"
                    class="btn-base btn-secundario px-3 text-xs"
                    onclick={() => abrirModal({ tipo: 'cambiar_equipo', dispositivo_id: b.dispositivo_id })}
                    data-testid="cambiar-equipo"
                  >
                    Cambiar equipo
                  </button>
                {/if}
                <button
                  type="button"
                  class="w-11 h-11 rounded-lg text-secundario hover:text-primario font-bold cursor-pointer"
                  title="Quitar"
                  aria-label="Quitar {b.nombre} ({b.dispositivo_id})"
                  onclick={() => abrirModal({ tipo: 'quitar', dispositivo_id: b.dispositivo_id })}
                  data-testid="quitar"
                >
                  ✕
                </button>
              </div>
            </div>
          {/each}
        </div>
      {:else if inc}
        <p class="text-sm text-secundario">Aún no hay equipos enlazados.</p>
      {:else}
        <p class="text-sm text-secundario">Abre el incidente para enlazar equipos.</p>
      {/if}

      {#if conAvisos > 0}
        <div class="mt-3 p-3 rounded-lg text-xs font-semibold bg-alerta-fondo text-alerta-texto" data-testid="aviso-equipos">
          Hay {conAvisos === 1 ? 'un equipo' : `${conAvisos} equipos`} con avisos de batería, reporte o clave. Revísalos antes de desplegar (SIS-CON-07).
        </div>
      {/if}
    </section>

    <div class="flex items-center justify-between pt-2">
      <span class="text-xs text-secundario">
        Equipos listos para despliegue: <strong class="text-primario">{listos}</strong>{#if enlazados.length}&nbsp;de {enlazados.length}{/if}
      </span>
      <button type="button" class="btn-base btn-primario px-6" disabled={!inc || enlazados.length === 0} onclick={oniniciar} data-testid="iniciar-operativa">
        Iniciar Vista Operativa →
      </button>
    </div>
  </main>
</div>

{#snippet gateway()}
  <div>
    <div class="block text-xs font-semibold text-secundario mb-1">Gateway Puesto de Mando</div>
    {#if enlace?.conectado}
      <div class="h-[44px] px-3 rounded-lg flex items-center gap-2 text-xs font-semibold bg-ok-fondo text-ok-texto">● Gateway conectado</div>
    {:else}
      <div class="h-[44px] px-3 rounded-lg flex items-center gap-2 text-xs font-semibold bg-alerta-fondo text-alerta-texto border border-alerta">
        ▲ Sin enlace con el gateway{enlace?.fuente === null ? ' (sin fuente de datos)' : ''}
      </div>
    {/if}
  </div>
{/snippet}
