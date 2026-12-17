<script lang="ts">
  // Pantalla de Apertura de Incidente (Rediseño operativo CBP Peñaflor):
  // Los nodos sin caracterizar son la norma. Se configura el incidente y se muestra un resumen
  // informativo de los beacons ya detectados en el aire por compañía.
  // "Iniciar Vista Operativa →" queda habilitado apenas el incidente está abierto (0 enlaces obligatorios).
  import { accion, ErrorApi } from '../api/cliente';
  import type { Bombero, Compania } from '../api/tipos';
  import { desbloquear, sonido } from '../audio.svelte';
  import AvisoModoSombra from '../components/AvisoModoSombra.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import StatusIcon from '../components/StatusIcon.svelte';
  import { chipSobreHex, etiquetaPerfil, horaServidor, horasMin, textoSobreHex } from '../formato';
  import { plataforma } from '../plataforma';
  import { servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, incidente, nodos, salud } from '../vista';

  interface Props {
    oncambiarperfil: () => void;
    oniniciar: () => void;
  }
  let { oncambiarperfil, oniniciar }: Props = $props();

  const TIPOS = [
    { id: 'forestal', texto: 'Forestal' },
    { id: 'estructural', texto: 'Estructural' },
    { id: 'entrenamiento', texto: 'Entrenamiento' },
  ];

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const activos = $derived(bomberos(servidor.entidades));
  const libres = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const opcionesTZona = $derived(servidor.parametros?.t_zona_opciones_min ?? []);
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto);

  // Resumen de beacons detectados agrupados por compañía CBP
  const resumenCompanias = $derived.by(() => {
    const mapa = new Map<number | string, { compania: Compania | null; total: number; caracterizados: number; nodos: Bombero[] }>();
    for (const c of servidor.companias) {
      mapa.set(c.id, { compania: c, total: 0, caracterizados: 0, nodos: [] });
    }
    for (const b of activos) {
      const k = b.compania_id ?? 'otra';
      let grupo = mapa.get(k);
      if (!grupo) {
        grupo = { compania: null, total: 0, caracterizados: 0, nodos: [] };
        mapa.set(k, grupo);
      }
      grupo.total += 1;
      if (b.caracterizado) grupo.caracterizados += 1;
      grupo.nodos.push(b);
    }
    return [...mapa.values()].filter((g) => g.total > 0);
  });

  const totalDetectados = $derived(activos.length + libres.length);
  const totalCaracterizados = $derived(activos.filter((b) => b.caracterizado).length);

  // 1. Incidente
  let nombre = $state('');
  let tipo = $state('forestal');
  let tZona = $state('');
  let modoSombra = $state(true);
  let modoSombraInicializado = false;
  let abriendo = $state(false);
  const puedeAbrir = $derived(nombre.trim() !== '' && tZona !== '' && !abriendo);

  $effect(() => {
    if (!modoSombraInicializado && servidor.parametros) {
      modoSombraInicializado = true;
      modoSombra = servidor.parametros.modo_sombra_defecto ?? true;
    }
  });

  function mensajeError(e: unknown): string {
    if (!(e instanceof ErrorApi)) return 'No se pudo contactar al servidor local.';
    return e.message;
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
      avisar('Incidente abierto. Ya puedes iniciar la Vista Operativa.', 'ok');
    } catch (e) {
      avisar(mensajeError(e), 'danger');
    } finally {
      abriendo = false;
    }
  }
</script>

<div class="min-h-screen flex flex-col bg-lienzo">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <header class="h-[56px] bg-superficie border-b border-suave px-4 flex items-center justify-between gap-3">
    <div class="flex items-center gap-3 min-w-0">
      <button type="button" class="text-sm font-semibold text-secundario hover:text-primario cursor-pointer shrink-0" onclick={oncambiarperfil}>← Cambiar perfil</button>
      <span class="text-suave">|</span>
      <span class="font-bold text-primario truncate">Apertura de Incidente</span>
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
      <h2 class="text-base font-bold text-primario mb-3">1. Configuración del Incidente</h2>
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
              Operar en modo sombra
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

    <!-- 2. Resumen informativo de beacons detectados en el aire -->
    <section class="bg-superficie border border-suave rounded-xl p-4 sm:p-5">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h2 class="text-base font-bold text-primario">2. Beacons detectados en el aire</h2>
          <p class="text-xs text-secundario">
            Los nodos que transmitan aparecen automáticamente en la Vista Operativa y en Panel Personal. La caracterización es opcional y puede hacerse durante la emergencia.
          </p>
        </div>
        <span class="px-2.5 py-1 rounded-full text-xs font-bold bg-superficie-alt border border-suave text-primario" data-testid="resumen-beacons-conteo">
          {totalDetectados} detectados · {totalCaracterizados} caracterizados
        </span>
      </div>

      {#if resumenCompanias.length > 0}
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3" data-testid="resumen-companias">
          {#each resumenCompanias as g (g.compania?.id ?? 'otra')}
            {@const bgCia = g.compania?.color_hex ?? '#404040'}
            <div class="rounded-lg border border-suave bg-superficie-alt/50 overflow-hidden">
              <div
                class="px-3 py-1.5 flex items-center justify-between text-xs font-bold border-b border-suave/70"
                style="background-color: {bgCia}; color: {textoSobreHex(bgCia)}"
              >
                <span>{g.compania?.nombre ?? 'Sin compañía'}</span>
                <span>{g.total}</span>
              </div>
              <div class="p-2.5 flex flex-wrap gap-1.5">
                {#each g.nodos as b (b.bombero_id)}
                  <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium bg-superficie border border-suave text-primario">
                    <StatusIcon estado={b.estado} />
                    <span class="font-mono font-bold">{b.codigo_oficial ?? b.dispositivo_id}</span>
                    {#if b.caracterizado}
                      <span class="truncate max-w-[110px]">{b.nombre}</span>
                    {:else}
                      <span class="text-secundario italic">Sin caract.</span>
                    {/if}
                  </span>
                {/each}
              </div>
            </div>
          {/each}
        </div>
      {:else if libres.length > 0}
        <div class="flex flex-wrap gap-2" data-testid="resumen-libres">
          {#each libres as n (n.dispositivo_id)}
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-mono font-semibold bg-superficie-alt border border-suave text-primario">
              <StatusIcon estado={n.estado} />
              {n.dispositivo_id}
            </span>
          {/each}
        </div>
      {:else}
        <p class="text-sm text-secundario">
          Aún no se han recibido latidos de wearables. Puedes iniciar la Vista Operativa y los nodos se incorporarán apenas transmitan.
        </p>
      {/if}
    </section>

    <div class="flex items-center justify-between pt-2">
      <span class="text-xs text-secundario">
        {#if inc}
          Incidente activo · listo para pasar al Mapa Principal sin enlaces obligatorios.
        {:else}
          Abre el incidente para habilitar la Vista Operativa.
        {/if}
      </span>
      <button type="button" class="btn-base btn-primario px-6" disabled={!inc} onclick={oniniciar} data-testid="iniciar-operativa">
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
