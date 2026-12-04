<script lang="ts">
  // Panel 2 — Panel Personal (Diseño 1: Split 2 columnas, CBP Peñaflor):
  // * Barra superior de filtros: especialidades (sin ERA), "Sin cuadrilla", "Solo sin caracterizar"
  //   y botón "+ Nueva cuadrilla" (creación instantánea sin modal).
  // * Columna izquierda: Personal por Compañía (1ª–6ª con color oficial en encabezado), listando
  //   todos los beacons activos (caracterizados y sin caracterizar), con caracterización inline
  //   (+ Nº servicio con autocompletado desde /api/padron) y drag & drop hacia cuadrillas.
  // * Columna derecha: Tablero de Cuadrillas con edición 100 % inline (nombre, tarea, líder ★,
  //   Desplegar/Replegar) y tarjeta dropzone "+ Crear cuadrilla" que crea la cuadrilla al soltar
  //   un beacon/voluntario sobre ella (sin modal).
  import { operar, textoError } from '../acciones';
  import { obtener } from '../api/cliente';
  import type { AvisoMinimo, Bombero, Compania, Cuadrilla, Nodo, VoluntarioPadron } from '../api/tipos';
  import { duracion } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas, nodos } from '../vista';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  const ESPECIALIDADES = [
    'GTO Forestal',
    'Op. Rescate',
    'Op. Trauma',
    'Investigador de Incendios',
  ] as const;

  let filtroEsp = $state<string>('Todas');
  let soloSinCuadrilla = $state(false);
  let soloSinCaracterizar = $state(false);
  let busqueda = $state('');

  // Caracterización inline en la columna de personal
  let editandoNodo = $state<string | null>(null);
  let consultaPadron = $state('');
  let sugerenciasPadron = $state<VoluntarioPadron[]>([]);
  let guardandoCar = $state(false);

  // Edición inline de cuadrillas (nombre y tarea)
  let editandoNombreCu = $state<number | null>(null);
  let borradorNombreCu = $state('');
  let borradoresTarea = $state<Record<number, string>>({});
  let creandoCuadrilla = $state(false);
  let procesandoCu = $state<number | null>(null);

  // Estado de Drag & Drop
  type Arrastrado = { tipo: 'bombero'; bombero_id: number } | { tipo: 'libre'; dispositivo_id: string };
  let arrastrando = $state<Arrastrado | null>(null);
  let destinoHover = $state<string | null>(null); // 'nueva' | `cuadrilla:${id}`

  const todosBomberos = $derived(bomberos(servidor.entidades));
  const libres = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  const bomberoPorId = $derived(new Map(todosBomberos.map((b) => [b.bombero_id, b])));
  const cuadrillaPorId = $derived(new Map(listaCuadrillas.map((c) => [c.id, c])));

  function coincideFiltros(b: Bombero): boolean {
    if (soloSinCuadrilla && b.cuadrilla_id !== null) return false;
    if (soloSinCaracterizar && b.caracterizado) return false;
    if (filtroEsp !== 'Todas' && !b.especialidades.includes(filtroEsp)) return false;
    const q = busqueda.trim().toLowerCase();
    if (q) {
      const txt = `${b.nombre} ${b.dispositivo_id} ${b.numero_servicio ?? ''} ${b.rango ?? ''} ${b.codigo_oficial ?? ''}`.toLowerCase();
      if (!txt.includes(q)) return false;
    }
    return true;
  }

  const gruposCompania = $derived.by(() => {
    const mapa = new Map<number | string, { compania: Compania | null; items: Bombero[] }>();
    for (const c of servidor.companias) {
      mapa.set(c.id, { compania: c, items: [] });
    }
    for (const b of todosBomberos) {
      if (!coincideFiltros(b)) continue;
      const k = b.compania_id ?? 'otra';
      let g = mapa.get(k);
      if (!g) {
        g = { compania: null, items: [] };
        mapa.set(k, g);
      }
      g.items.push(b);
    }
    const res = [...mapa.values()].filter((g) => g.items.length > 0);
    for (const g of res) {
      g.items.sort((a, b) => {
        if (a.orden_mando !== b.orden_mando) return a.orden_mando - b.orden_mando;
        if (a.caracterizado !== b.caracterizado) return a.caracterizado ? -1 : 1;
        return a.dispositivo_id.localeCompare(b.dispositivo_id, 'es', { numeric: true });
      });
    }
    return res;
  });

  // --- Caracterización inline ---
  function abrirEditorCar(dispositivoId: string): void {
    if (editandoNodo === dispositivoId) {
      editandoNodo = null;
      return;
    }
    editandoNodo = dispositivoId;
    consultaPadron = '';
    sugerenciasPadron = [];
  }

  async function buscarEnPadron(q: string): Promise<void> {
    consultaPadron = q;
    if (!q.trim()) {
      sugerenciasPadron = [];
      return;
    }
    try {
      const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(q.trim())}&limite=6`);
      sugerenciasPadron = r.voluntarios;
    } catch {
      sugerenciasPadron = [];
    }
  }

  async function caracterizar(dispositivoId: string, payload: { numero_servicio?: number; nombre?: string }): Promise<void> {
    guardandoCar = true;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(dispositivoId)}/caracterizar`, payload);
      avisar(`Nodo ${dispositivoId} caracterizado.`, 'ok');
      editandoNodo = null;
      consultaPadron = '';
      sugerenciasPadron = [];
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      guardandoCar = false;
    }
  }

  async function enviarCar(dispositivoId: string): Promise<void> {
    const q = consultaPadron.trim();
    if (!q) return;
    if (/^\d+$/.test(q)) {
      await caracterizar(dispositivoId, { numero_servicio: Number(q) });
    } else if (sugerenciasPadron.length === 1) {
      await caracterizar(dispositivoId, { numero_servicio: sugerenciasPadron[0].numero_servicio });
    } else {
      await caracterizar(dispositivoId, { nombre: q });
    }
  }

  // --- Cuadrillas inline (sin modal) ---
  async function crearCuadrillaInline(inicial?: Arrastrado): Promise<void> {
    if (creandoCuadrilla) return;
    creandoCuadrilla = true;
    try {
      const cuerpo: Record<string, unknown> = { auto_lider: true };
      if (inicial?.tipo === 'bombero') cuerpo.miembros = [inicial.bombero_id];
      if (inicial?.tipo === 'libre') cuerpo.dispositivo_ids = [inicial.dispositivo_id];
      await operar<{ id: number; aviso_minimo: AvisoMinimo | null }>('POST', '/api/cuadrillas', cuerpo);
      avisar('Cuadrilla creada.', 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      creandoCuadrilla = false;
    }
  }

  function iniciarEdicionNombre(c: Cuadrilla): void {
    editandoNombreCu = c.id;
    borradorNombreCu = c.nombre;
  }

  async function guardarNombreCu(c: Cuadrilla): Promise<void> {
    const nuevo = borradorNombreCu.trim();
    editandoNombreCu = null;
    if (!nuevo || nuevo === c.nombre) return;
    try {
      await operar('PATCH', `/api/cuadrillas/${c.id}`, { nombre: nuevo });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
  }

  async function guardarTareaCu(c: Cuadrilla): Promise<void> {
    const texto = (borradoresTarea[c.id] ?? c.tarea ?? '').trim();
    if (texto === (c.tarea ?? '')) return;
    try {
      await operar('PATCH', `/api/cuadrillas/${c.id}`, { tarea: texto });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
  }

  async function fijarLider(cuadrillaId: number, bomberoId: number): Promise<void> {
    try {
      await operar('PATCH', `/api/cuadrillas/${cuadrillaId}`, { lider_bombero_id: bomberoId });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
  }

  async function retirarDeCuadrilla(cuadrillaId: number, bomberoId: number): Promise<void> {
    try {
      await operar('PATCH', `/api/cuadrillas/${cuadrillaId}`, { retirar: [bomberoId] });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
  }

  async function alternarDespliegue(c: Cuadrilla): Promise<void> {
    procesandoCu = c.id;
    try {
      const ruta = c.desplegada_desde ? `/api/cuadrillas/${c.id}/replegar` : `/api/cuadrillas/${c.id}/desplegar`;
      await operar('POST', ruta);
      avisar(c.desplegada_desde ? `${c.nombre} replegada.` : `${c.nombre} desplegada.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      procesandoCu = null;
    }
  }

  // --- Drag & Drop ---
  function onDragStartBombero(e: DragEvent, bomberoId: number): void {
    arrastrando = { tipo: 'bombero', bombero_id: bomberoId };
    e.dataTransfer?.setData('application/json', JSON.stringify(arrastrando));
    if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move';
  }

  function onDragStartLibre(e: DragEvent, dispositivoId: string): void {
    arrastrando = { tipo: 'libre', dispositivo_id: dispositivoId };
    e.dataTransfer?.setData('application/json', JSON.stringify(arrastrando));
    if (e.dataTransfer) e.dataTransfer.effectAllowed = 'move';
  }

  function leerArrastrado(e: DragEvent): Arrastrado | null {
    if (arrastrando) return arrastrando;
    try {
      const txt = e.dataTransfer?.getData('application/json');
      return txt ? (JSON.parse(txt) as Arrastrado) : null;
    } catch {
      return null;
    }
  }

  function onDragEnd(): void {
    arrastrando = null;
    destinoHover = null;
  }

  async function soltarEnCuadrilla(e: DragEvent, cuadrillaId: number): Promise<void> {
    e.preventDefault();
    destinoHover = null;
    const item = leerArrastrado(e);
    arrastrando = null;
    if (!item) return;
    try {
      if (item.tipo === 'bombero') {
        await operar('PATCH', `/api/cuadrillas/${cuadrillaId}`, { agregar: [item.bombero_id] });
      } else {
        await operar('PATCH', `/api/cuadrillas/${cuadrillaId}`, { agregar_dispositivos: [item.dispositivo_id] });
      }
    } catch (err) {
      avisar(textoError(err), 'danger');
    }
  }

  async function soltarEnCrearCuadrilla(e: DragEvent): Promise<void> {
    e.preventDefault();
    destinoHover = null;
    const item = leerArrastrado(e);
    arrastrando = null;
    await crearCuadrillaInline(item ?? undefined);
  }
</script>

{#snippet editorCaracterizacion(dispositivoId: string)}
  {#if editandoNodo === dispositivoId}
    <form
      class="mt-2 p-2 rounded-lg bg-superficie-alt border border-suave space-y-1.5"
      onsubmit={(ev) => {
        ev.preventDefault();
        void enviarCar(dispositivoId);
      }}
      data-testid="editor-inline-car"
    >
      <div class="flex gap-1.5">
        <input
          type="text"
          class="campo text-xs py-1 flex-1 min-w-0"
          placeholder="Nº servicio (ej. 301) o nombre…"
          value={consultaPadron}
          oninput={(ev) => buscarEnPadron((ev.target as HTMLInputElement).value)}
          autocomplete="off"
          data-testid="input-inline-car"
        />
        <button type="submit" class="btn-base btn-primario px-2.5 text-xs" disabled={guardandoCar || !consultaPadron.trim()}>
          Guardar
        </button>
      </div>
      {#if sugerenciasPadron.length > 0}
        <div class="max-h-28 overflow-y-auto divide-y divide-suave rounded border border-suave bg-superficie text-xs">
          {#each sugerenciasPadron as v (v.numero_servicio)}
            <button
              type="button"
              class="w-full px-2 py-1 text-left hover:bg-superficie-alt flex items-center justify-between gap-2 cursor-pointer"
              onclick={() => caracterizar(dispositivoId, { numero_servicio: v.numero_servicio })}
            >
              <span><strong class="font-mono">#{v.numero_servicio}</strong> {v.nombre}</span>
              <span class="text-[10px] text-secundario">{v.rango} · {v.compania_nombre_corto ?? ''}</span>
            </button>
          {/each}
        </div>
      {/if}
    </form>
  {/if}
{/snippet}

<div class="flex-1 min-h-0 flex flex-col overflow-hidden bg-lienzo" data-testid="panel-personal">
  <!-- Barra superior de filtros y botón + Nueva cuadrilla -->
  <div class="px-3 sm:px-4 py-2.5 bg-superficie border-b border-suave flex flex-wrap items-center justify-between gap-2 shrink-0">
    <div class="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        class="px-2.5 py-1 rounded-full text-xs font-semibold border cursor-pointer {filtroEsp === 'Todas'
          ? 'bg-accion text-sobre-primaria border-accion'
          : 'bg-superficie-alt text-secundario border-suave hover:text-primario'}"
        onclick={() => (filtroEsp = 'Todas')}
        data-testid="filtro-esp-todas"
      >
        Todas
      </button>
      {#each ESPECIALIDADES as esp (esp)}
        <button
          type="button"
          class="px-2.5 py-1 rounded-full text-xs font-semibold border cursor-pointer {filtroEsp === esp
            ? 'bg-accion text-sobre-primaria border-accion'
            : 'bg-superficie-alt text-secundario border-suave hover:text-primario'}"
          onclick={() => (filtroEsp = esp)}
          data-testid="filtro-esp"
        >
          {esp}
        </button>
      {/each}

      <span class="h-4 w-px bg-suave mx-1 hidden sm:inline-block"></span>

      <label class="inline-flex items-center gap-1.5 text-xs font-semibold text-primario cursor-pointer select-none px-1">
        <input type="checkbox" class="w-4 h-4 accent-accion" bind:checked={soloSinCuadrilla} data-testid="check-sin-cuadrilla" />
        Sin cuadrilla
      </label>
      <label class="inline-flex items-center gap-1.5 text-xs font-semibold text-primario cursor-pointer select-none px-1">
        <input type="checkbox" class="w-4 h-4 accent-accion" bind:checked={soloSinCaracterizar} data-testid="check-sin-caracterizar" />
        Solo sin caracterizar
      </label>
    </div>

    <div class="flex items-center gap-2">
      <input
        type="search"
        class="campo py-1.5 text-xs w-44"
        placeholder="Buscar nodo o nombre…"
        bind:value={busqueda}
        data-testid="buscar-personal"
      />
      <button
        type="button"
        class="btn-base btn-primario px-3.5 text-xs shrink-0"
        disabled={creandoCuadrilla}
        onclick={() => crearCuadrillaInline()}
        data-testid="btn-nueva-cuadrilla"
      >
        + Nueva cuadrilla
      </button>
    </div>
  </div>

  <!-- Split 2 columnas (Diseño 1): Izquierda Personal por Compañía · Derecha Tablero de Cuadrillas -->
  <div class="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-[minmax(360px,1.05fr)_minmax(420px,1.35fr)] overflow-hidden">
    <!-- Columna izquierda: Personal por Compañía -->
    <section class="border-r border-suave overflow-y-auto p-3 space-y-3 bg-superficie/40" data-testid="columna-personal-companias">
      {#each gruposCompania as g (g.compania?.id ?? 'otra')}
        <div class="rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs" data-testid="bloque-compania">
          <div
            class="px-3 py-1.5 flex items-center justify-between text-xs font-bold text-white"
            style="background-color: {g.compania?.color_hex ?? '#4B5563'}"
          >
            <span>{g.compania?.nombre ?? 'Sin compañía asignada'}</span>
            <span class="px-1.5 py-0.5 rounded bg-black/25 text-[11px]">{g.items.length}</span>
          </div>

          <div class="divide-y divide-suave/60">
            {#each g.items as b (b.bombero_id)}
              {@const cuActual = b.cuadrilla_id !== null ? cuadrillaPorId.get(b.cuadrilla_id) : null}
              <div
                class="p-2.5 hover:bg-superficie-alt/50 transition-colors cursor-grab active:cursor-grabbing"
                draggable="true"
                ondragstart={(e) => onDragStartBombero(e, b.bombero_id)}
                ondragend={onDragEnd}
                role="listitem"
                data-testid="tarjeta-personal"
                data-bombero-id={b.bombero_id}
                data-equipo={b.dispositivo_id}
              >
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-2 min-w-0">
                    {@render editorCaracterizacion(b.dispositivo_id)}
                  </div>
                </div>

                {#if editandoNodo === b.dispositivo_id}
                  <form
                    class="mt-2 p-2 rounded-lg bg-superficie-alt border border-suave space-y-1.5"
                    onsubmit={(ev) => {
                      ev.preventDefault();
                      void enviarCar(b.dispositivo_id);
                    }}
                    data-testid="editor-inline-car"
                  >
                    <div class="flex gap-1.5">
                      <input
                        type="text"
                        class="campo text-xs py-1 flex-1 min-w-0"
                        placeholder="Nº servicio (ej. 301) o nombre…"
                        value={consultaPadron}
                        oninput={(ev) => buscarEnPadron((ev.target as HTMLInputElement).value)}
                        autocomplete="off"
                        data-testid="input-inline-car"
                      />
                      <button type="submit" class="btn-base btn-primario px-2.5 text-xs" disabled={guardandoCar || !consultaPadron.trim()}>
                        Guardar
                      </button>
                    </div>
                    {#if sugerenciasPadron.length > 0}
                      <div class="max-h-28 overflow-y-auto divide-y divide-suave rounded border border-suave bg-superficie text-xs">
                        {#each sugerenciasPadron as v (v.numero_servicio)}
                          <button
                            type="button"
                            class="w-full px-2 py-1 text-left hover:bg-superficie-alt flex items-center justify-between gap-2 cursor-pointer"
                            onclick={() => caracterizar(b.dispositivo_id, { numero_servicio: v.numero_servicio })}
                          >
                            <span><strong class="font-mono">#{v.numero_servicio}</strong> {v.nombre}</span>
                            <span class="text-[10px] text-secundario">{v.rango} · {v.compania_nombre_corto ?? ''}</span>
                          </button>
                        {/each}
                      </div>
                    {/if}
                  </form>
                {/if}
              </div>
            {/each}
          </div>
        </div>
      {:else}
        <p class="p-4 text-sm text-secundario">No hay beacons que coincidan con los filtros activos.</p>
      {/each}

      {#if libres.length > 0 && filtroEsp === 'Todas'}
        <div class="rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs">
          <div class="px-3 py-1.5 flex items-center justify-between text-xs font-bold bg-superficie-alt text-primario">
            <span>Otros wearables detectados</span>
            <span>{libres.length}</span>
          </div>
          <div class="divide-y divide-suave/60">
            {#each libres as n (n.dispositivo_id)}
              <div
                class="p-2.5 flex items-center justify-between gap-2 cursor-grab"
                draggable="true"
                ondragstart={(e) => onDragStartLibre(e, n.dispositivo_id!)}
                ondragend={onDragEnd}
                role="listitem"
                data-testid="tarjeta-libre"
              >
                <div class="flex items-center gap-2 justify-between gap-2">
                  <div class="flex items-center gap-2">
                  <StatusIcon estado={n.estado} />
                  <span class="font-mono text-xs font-bold text-primario">Nodo {n.dispositivo_id}</span>
                  <span class="text-xs italic text-secundario">Sin caracterizar</span>
                </div>
                <button
                  type="button"
                  class="px-2 py-1 rounded-md text-[11px] font-bold border border-suave bg-superficie-alt hover:border-accion text-primario cursor-pointer"
                  onclick={() => abrirEditorCar(n.dispositivo_id!)}
                >
                  + Nº servicio
                </button>
              </div>
              </div>
              {@render editorCaracterizacion(n.dispositivo_id!)}
            {/each}
          </div>
        </div>
      {/if}
    </section>

    <!-- Columna derecha: Tablero de Cuadrillas (creación y edición 100 % inline) -->
    <section class="overflow-y-auto p-3 space-y-3" data-testid="columna-cuadrillas">
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-3">
        {#each listaCuadrillas as c (c.id)}
          {@const miembros = c.miembros.map((id) => bomberoPorId.get(id)).filter((x): x is Bombero => x !== undefined)}
          {@const desplegada = c.desplegada_desde !== null}
          {@const enHover = destinoHover === `cuadrilla:${c.id}`}
          <div
            class="rounded-xl border-2 bg-superficie p-3 flex flex-col gap-2.5 transition-colors {enHover
              ? 'border-accion bg-accion/5'
              : c.alerta_t_zona
                ? 'border-alerta'
                : 'border-suave'}"
            role="region"
            aria-label="Cuadrilla {c.nombre}"
            ondragover={(e) => {
              e.preventDefault();
              destinoHover = `cuadrilla:${c.id}`;
            }}
            ondragleave={() => {
              if (destinoHover === `cuadrilla:${c.id}`) destinoHover = null;
            }}
            ondrop={(e) => soltarEnCuadrilla(e, c.id)}
            data-testid="tarjeta-cuadrilla-personal"
            data-cuadrilla-id={c.id}
          >
            <!-- Encabezado con edición inline de nombre -->
            <div class="flex items-center justify-between gap-2">
              <div class="min-w-0 flex-1">
                {#if editandoNombreCu === c.id}
                  <input
                    type="text"
                    class="campo py-1 text-sm font-bold w-full"
                    bind:value={borradorNombreCu}
                    onblur={() => guardarNombreCu(c)}
                    onkeydown={(e) => {
                      if (e.key === 'Enter') void guardarNombreCu(c);
                      if (e.key === 'Escape') editandoNombreCu = null;
                    }}
                    data-testid="input-nombre-cuadrilla"
                  />
                {:else}
                  <button
                    type="button"
                    class="text-left font-bold text-sm text-primario hover:text-accion truncate cursor-pointer"
                    title="Clic para renombrar cuadrilla"
                    onclick={() => iniciarEdicionNombre(c)}
                    data-testid="titulo-cuadrilla"
                  >
                    {c.nombre}
                  </button>
                {/if}
              </div>

              <div class="flex items-center gap-1.5 shrink-0">
                {#if desplegada}
                  <span class="px-2 py-0.5 rounded text-[11px] font-bold tabular-nums {c.alerta_t_zona ? 'bg-alerta-fondo text-alerta-texto' : 'bg-ok-fondo text-ok-texto'}">
                    {duracion(segundosDesde(c.desplegada_desde))}
                  </span>
                {:else}
                  <span class="px-2 py-0.5 rounded text-[11px] font-semibold bg-superficie-alt text-secundario">Replegada</span>
                {/if}
                <button
                  type="button"
                  class="px-2.5 py-1 rounded-md text-xs font-bold cursor-pointer {desplegada ? 'btn-secundario' : 'btn-primario'}"
                  disabled={procesandoCu === c.id}
                  onclick={() => alternarDespliegue(c)}
                  data-testid="btn-desplegar-cuadrilla"
                >
                  {desplegada ? 'Replegar' : 'Desplegar'}
                </button>
                <button
                  type="button"
                  class="w-7 h-7 rounded text-secundario hover:text-mayday-texto hover:bg-mayday-fondo font-bold cursor-pointer"
                  title="Disolver cuadrilla"
                  aria-label="Disolver {c.nombre}"
                  onclick={() => abrirModal({ tipo: 'disolver', cuadrilla_id: c.id })}
                  data-testid="btn-disolver-cuadrilla"
                >
                  ✕
                </button>
              </div>
            </div>

            <!-- Campo inline de tarea / función -->
            <input
              type="text"
              class="campo py-1 text-xs"
              placeholder="Función o sector asignado (ej. Cortafuego norte)…"
              value={borradoresTarea[c.id] ?? c.tarea ?? ''}
              oninput={(e) => (borradoresTarea[c.id] = (e.target as HTMLInputElement).value)}
              onblur={() => guardarTareaCu(c)}
              onkeydown={(e) => {
                if (e.key === 'Enter') (e.target as HTMLInputElement).blur();
              }}
              data-testid="input-tarea-cuadrilla"
            />

            <!-- Integrantes de la cuadrilla -->
            <div class="space-y-1 min-h-[44px]">
              {#each miembros as m (m.bombero_id)}
                <div
                  class="px-2 py-1.5 rounded-lg bg-superficie-alt/70 border border-suave/70 flex items-center justify-between gap-2 text-xs cursor-grab"
                  draggable="true"
                  ondragstart={(e) => onDragStartBombero(e, m.bombero_id)}
                  ondragend={onDragEnd}
                  role="listitem"
                  data-testid="miembro-cuadrilla-item"
                >
                  <div class="flex items-center gap-1.5 min-w-0">
                    <button
                      type="button"
                      class="text-sm leading-none cursor-pointer {m.lider ? 'text-alerta' : 'text-secundario/40 hover:text-primario'}"
                      title={m.lider ? 'Líder actual' : 'Designar como líder'}
                      onclick={() => fijarLider(c.id, m.bombero_id)}
                      data-testid="btn-lider-estrella"
                    >
                      ★
                    </button>
                    <StatusIcon estado={m.estado} />
                    {#if m.compania_color}
                      <span class="w-2 h-2 rounded-full shrink-0" style="background-color: {m.compania_color}"></span>
                    {/if}
                    <span class="font-mono font-bold text-[11px] shrink-0">{m.codigo_oficial ?? m.dispositivo_id}</span>
                    <span class="truncate {m.caracterizado ? 'font-medium text-primario' : 'italic text-secundario'}">
                      {m.caracterizado ? m.nombre : 'Sin caracterizar'}
                    </span>
                  </div>
                  <button
                    type="button"
                    class="text-secundario hover:text-primario font-bold px-1 cursor-pointer"
                    title="Quitar de la cuadrilla"
                    onclick={() => retirarDeCuadrilla(c.id, m.bombero_id)}
                  >
                    ×
                  </button>
                </div>
              {:else}
                <div class="py-3 text-center text-xs text-secundario border border-dashed border-suave rounded-lg">
                  Arrastra personal aquí para integrar esta cuadrilla
                </div>
              {/each}
            </div>
          </div>
        {/each}

        <!-- Tarjeta dropzone "+ Crear cuadrilla" (arrastrar un voluntario crea la cuadrilla al instante, sin modal) -->
        <button
          type="button"
          class="min-h-[140px] rounded-xl border-2 border-dashed p-4 flex flex-col items-center justify-center gap-1.5 text-center transition-colors cursor-pointer {destinoHover === 'nueva'
            ? 'border-accion bg-accion/10 text-accion'
            : 'border-suave hover:border-accion text-secundario hover:text-primario bg-superficie/40'}"
          ondragover={(e) => {
            e.preventDefault();
            destinoHover = 'nueva';
          }}
          ondragleave={() => {
            if (destinoHover === 'nueva') destinoHover = null;
          }}
          ondrop={soltarEnCrearCuadrilla}
          onclick={() => crearCuadrillaInline()}
          data-testid="dropzone-crear-cuadrilla"
        >
          <span class="text-xl font-bold">+ Crear cuadrilla</span>
          <span class="text-xs">Arrastra cualquier voluntario o nodo aquí, o haz clic para crear</span>
        </button>
      </div>
    </section>
  </div>
</div>
