<script lang="ts">
  // Panel 2 — Panel Personal (D90–D93):
  // * Filtros dinámicos desde `servidor.especialidades` (catálogo maestro del Cuerpo, D92).
  // * Columna izquierda: Comandancia arriba de las Compañías/Brigadas y "Sin compañía" al final;
  //   muestra personal con wearable y nominales sin equipo (D93), con caracterización inline,
  //   promoción a wearable libre y drag & drop hacia cuadrillas.
  // * Columna derecha: Tablero de Cuadrillas 100 % inline con badge "Sin tracking RF", entrada dual
  //   inline (buscador rápido de personal sin equipo + stepper - / + de sin_nominar) y dropzone
  //   "+ Crear cuadrilla".
  import { operar, textoError } from '../acciones';
  import { obtener } from '../api/cliente';
  import type { AvisoMinimo, Bombero, Compania, Cuadrilla, Nodo, VoluntarioPadron } from '../api/tipos';
  import { chipSobreHex, duracion, edad, textoPista, textoSobreHex, textoUtm } from '../formato';
  import { PERSONAL_MAX, PERSONAL_MIN, fijarPersonalPct, layout, resetPersonalPct } from '../stores/layout.svelte';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas, nodos } from '../vista';
  import DivisorPanel from './DivisorPanel.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  let filtroEsp = $state<string>('Todas');
  let soloSinCuadrilla = $state(false);
  let soloSinCaracterizar = $state(false);
  let busqueda = $state('');

  // Caracterización inline en la columna de personal
  let editandoNodo = $state<string | null>(null);
  let consultaPadron = $state('');
  let ultimaConsultaPadron = $state('');
  let sugerenciasPadron = $state<VoluntarioPadron[]>([]);
  let indiceSugPadron = $state(-1);
  let guardandoCar = $state(false);

  // Entrada inline de personal nominal sin wearable por cuadrilla (D93)
  let consultaNominalPorCu = $state<Record<number, string>>({});
  let ultimaNominalPorCu = $state<Record<number, string>>({});
  let sugerenciasNominalPorCu = $state<Record<number, VoluntarioPadron[]>>({});
  let agregandoNominalCu = $state<number | null>(null);

  // Nodos no identificados y ajenos (resueltos en Panel Personal)
  let verAjenos = $state(false);
  let procesandoNoId = $state<string | null>(null);

  // Slider dinámico entre lista de personal y cuadrillas
  let splitEl = $state<HTMLDivElement | null>(null);
  let anchoVentana = $state(typeof window !== 'undefined' ? window.innerWidth : 1280);
  const esDesktopSplit = $derived(anchoVentana >= 1024);

  function moverDivisorPersonal(deltaPx: number): void {
    const total = splitEl?.clientWidth ?? Math.max(800, anchoVentana);
    fijarPersonalPct(layout.personalPct + (deltaPx / total) * 100);
  }

  // Promoción inline de nominal -> wearable libre (D93)
  let promoviendoBombero = $state<number | null>(null);

  // Edición inline de cuadrillas (nombre y tarea)
  let editandoNombreCu = $state<number | null>(null);
  let borradorNombreCu = $state('');
  let borradoresTarea = $state<Record<number, string>>({});
  let creandoCuadrilla = $state(false);
  let procesandoCu = $state<number | null>(null);

  // Estado de Drag & Drop
  type Arrastrado = { tipo: 'bombero'; bombero_id: number } | { tipo: 'libre'; dispositivo_id: string };
  let arrastrando = $state<Arrastrado | null>(null);
  let destinoHover = $state<string | null>(null); // 'nueva' | 'sin_cia' | `cuadrilla:${id}`

  const todosBomberos = $derived(bomberos(servidor.entidades));
  const libres = $derived(nodos(servidor.entidades, 'sin_enlazar'));
  const desconocidos = $derived(nodos(servidor.entidades, 'no_identificado'));
  const noIdentificados = $derived(desconocidos.filter((n) => !n.ajeno));
  const ajenos = $derived(desconocidos.filter((n) => n.ajeno));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  const bomberoPorId = $derived(new Map(todosBomberos.map((b) => [b.bombero_id, b])));
  const cuadrillaPorId = $derived(new Map(listaCuadrillas.map((c) => [c.id, c])));
  const especialidadesFiltro = $derived(servidor.especialidades.filter((e) => e.mostrar_en_filtro));
  const abrevEsp = $derived(new Map(servidor.especialidades.map((e) => [e.nombre, e.abreviatura])));

  function normTxt(s: string): string {
    return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  function coincideFiltros(b: Bombero): boolean {
    if (soloSinCuadrilla && b.cuadrilla_id !== null) return false;
    if (soloSinCaracterizar && b.caracterizado) return false;
    if (filtroEsp !== 'Todas' && !b.especialidades.includes(filtroEsp)) return false;
    const q = normTxt(busqueda.trim());
    if (q) {
      const txt = normTxt(`${b.nombre} ${b.dispositivo_id ?? 'sin equipo'} ${b.numero_servicio ?? ''} ${b.rango ?? ''} ${b.codigo_oficial ?? ''}`);
      if (!txt.includes(q)) return false;
    }
    return true;
  }

  interface GrupoPersonal {
    clave: string;
    titulo: string;
    color: string;
    items: Bombero[];
  }

  // D92: Comandancia agrupada arriba de las compañías; luego compañías/brigadas; al final "Sin compañía".
  const gruposPersonal = $derived.by((): GrupoPersonal[] => {
    const comandancia: Bombero[] = [];
    const mapaCia = new Map<number, { compania: Compania; items: Bombero[] }>();
    for (const c of servidor.companias) {
      mapaCia.set(c.id, { compania: c, items: [] });
    }
    const sinCia: Bombero[] = [];

    for (const b of todosBomberos) {
      if (!coincideFiltros(b) || b.cuadrilla_id !== null) continue;
      if (b.ambito_mando === 'comandancia') {
        comandancia.push(b);
      } else if (b.compania_id !== null && mapaCia.has(b.compania_id)) {
        mapaCia.get(b.compania_id)!.items.push(b);
      } else {
        sinCia.push(b);
      }
    }

    const ordenar = (arr: Bombero[]): Bombero[] =>
      arr.sort((a, b) => {
        if (a.orden_mando !== b.orden_mando) return a.orden_mando - b.orden_mando;
        if (a.caracterizado !== b.caracterizado) return a.caracterizado ? -1 : 1;
        return (a.dispositivo_id ?? a.nombre).localeCompare(b.dispositivo_id ?? b.nombre, 'es', { numeric: true });
      });

    const res: GrupoPersonal[] = [];
    if (comandancia.length > 0) {
      res.push({
        clave: 'comandancia',
        titulo: servidor.cuerpo ? `Comandancia · ${servidor.cuerpo.sigla}` : 'Comandancia',
        color: servidor.cuerpo?.color_institucional ?? '#A3192E',
        items: ordenar(comandancia),
      });
    }
    for (const g of mapaCia.values()) {
      if (g.items.length > 0) {
        res.push({
          clave: `cia:${g.compania.id}`,
          titulo: g.compania.nombre,
          color: g.compania.color_hex,
          items: ordenar(g.items),
        });
      }
    }
    if (sinCia.length > 0 || todosBomberos.some((b) => b.compania_id === null)) {
      res.push({
        clave: 'sin_cia',
        titulo: 'Sin compañía asignada',
        color: '#404040',
        items: ordenar(sinCia),
      });
    }
    return res;
  });

  // --- Nodos no identificados / ajenos ---
  async function marcarAjeno(n: Nodo, ajeno: boolean): Promise<void> {
    const claveId = n.node_id_texto ?? String(n.node_id);
    procesandoNoId = claveId;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(claveId)}/ajeno`, { ajeno });
      avisar(
        ajeno
          ? `${n.node_id_texto} marcado como ajeno: pasa a "Ajenos". Sus maydays se siguen mostrando.`
          : `${n.node_id_texto} vuelve a "No identificados".`,
        'ok',
      );
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      procesandoNoId = null;
    }
  }

  // --- Caracterización inline (nombre, Nº bombero o clave de cargo como "43") ---
  function resolverSeleccionPadron(
    q: string,
    lista: VoluntarioPadron[],
    indiceElegido = -1,
  ): { numero_servicio?: number; nombre?: string } {
    if (indiceElegido >= 0 && indiceElegido < lista.length) {
      return { numero_servicio: lista[indiceElegido].numero_servicio };
    }
    if (/^\d+$/.test(q)) {
      const exactaNum = lista.find((v) => v.numero_servicio === Number(q));
      if (exactaNum) return { numero_servicio: exactaNum.numero_servicio };
    }
    const qNorm = normTxt(q);
    const exactaCargo = lista.find((v) => v.codigo_oficial && normTxt(v.codigo_oficial) === qNorm);
    if (exactaCargo) return { numero_servicio: exactaCargo.numero_servicio };
    if (lista.length === 1) return { numero_servicio: lista[0].numero_servicio };
    if (/^\d+$/.test(q)) return { numero_servicio: Number(q) };
    return { nombre: q };
  }

  function abrirEditorCar(dispositivoId: string): void {
    if (editandoNodo === dispositivoId) {
      editandoNodo = null;
      return;
    }
    editandoNodo = dispositivoId;
    consultaPadron = '';
    ultimaConsultaPadron = '';
    sugerenciasPadron = [];
    indiceSugPadron = -1;
  }

  async function buscarEnPadron(q: string): Promise<void> {
    consultaPadron = q;
    indiceSugPadron = -1;
    const limpio = q.trim();
    if (!limpio) {
      ultimaConsultaPadron = '';
      sugerenciasPadron = [];
      return;
    }
    try {
      const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(limpio)}&limite=6`);
      ultimaConsultaPadron = limpio;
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
      ultimaConsultaPadron = '';
      sugerenciasPadron = [];
      indiceSugPadron = -1;
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      guardandoCar = false;
    }
  }

  async function enviarCar(dispositivoId: string): Promise<void> {
    const q = consultaPadron.trim();
    if (!q) return;
    let lista = sugerenciasPadron;
    if (q !== ultimaConsultaPadron || lista.length === 0) {
      try {
        const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(q)}&limite=6`);
        lista = r.voluntarios;
      } catch {
        lista = [];
      }
    }
    await caracterizar(dispositivoId, resolverSeleccionPadron(q, lista, indiceSugPadron));
  }

  function tecladoCar(ev: KeyboardEvent): void {
    if (ev.key === 'ArrowDown' && sugerenciasPadron.length > 0) {
      ev.preventDefault();
      indiceSugPadron = (indiceSugPadron + 1) % sugerenciasPadron.length;
    } else if (ev.key === 'ArrowUp' && sugerenciasPadron.length > 0) {
      ev.preventDefault();
      indiceSugPadron = indiceSugPadron <= 0 ? sugerenciasPadron.length - 1 : indiceSugPadron - 1;
    } else if (ev.key === 'Escape') {
      editandoNodo = null;
    }
  }

  // --- D93: Personal nominal sin wearable y sin_nominar ---
  async function buscarNominalCu(cuadrillaId: number, q: string): Promise<void> {
    consultaNominalPorCu[cuadrillaId] = q;
    const limpio = q.trim();
    if (!limpio) {
      ultimaNominalPorCu[cuadrillaId] = '';
      sugerenciasNominalPorCu[cuadrillaId] = [];
      return;
    }
    try {
      const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(limpio)}&limite=5`);
      ultimaNominalPorCu[cuadrillaId] = limpio;
      sugerenciasNominalPorCu[cuadrillaId] = r.voluntarios;
    } catch {
      sugerenciasNominalPorCu[cuadrillaId] = [];
    }
  }

  async function incorporarNominal(
    cuadrillaId: number,
    payload: { numero_servicio?: number; nombre?: string },
  ): Promise<void> {
    agregandoNominalCu = cuadrillaId;
    try {
      await operar('POST', '/api/personal/nominal', { ...payload, cuadrilla_id: cuadrillaId });
      consultaNominalPorCu[cuadrillaId] = '';
      ultimaNominalPorCu[cuadrillaId] = '';
      sugerenciasNominalPorCu[cuadrillaId] = [];
      avisar('Integrante sin equipo agregado a la cuadrilla.', 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      agregandoNominalCu = null;
    }
  }

  async function enviarNominalCu(cuadrillaId: number): Promise<void> {
    const q = (consultaNominalPorCu[cuadrillaId] ?? '').trim();
    if (!q) return;
    let sugs = sugerenciasNominalPorCu[cuadrillaId] ?? [];
    if (q !== (ultimaNominalPorCu[cuadrillaId] ?? '') || sugs.length === 0) {
      try {
        const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(q)}&limite=5`);
        sugs = r.voluntarios;
      } catch {
        sugs = [];
      }
    }
    await incorporarNominal(cuadrillaId, resolverSeleccionPadron(q, sugs));
  }

  async function ajustarSinNominar(c: Cuadrilla, delta: number): Promise<void> {
    const nuevo = Math.max(0, (c.sin_nominar ?? 0) + delta);
    if (nuevo === (c.sin_nominar ?? 0)) return;
    try {
      await operar('PATCH', `/api/cuadrillas/${c.id}`, { sin_nominar: nuevo });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
  }

  async function promoverConWearable(bomberoId: number, dispositivoId: string): Promise<void> {
    try {
      await operar('POST', `/api/personal/${bomberoId}/enlazar-equipo`, { dispositivo_id: dispositivoId });
      promoviendoBombero = null;
      avisar(`Equipo ${dispositivoId} enlazado al bombero.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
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

  async function soltarEnSinCia(e: DragEvent): Promise<void> {
    e.preventDefault();
    destinoHover = null;
    const item = leerArrastrado(e);
    arrastrando = null;
    if (item?.tipo !== 'bombero') return;

    const b = bomberoPorId.get(item.bombero_id);
    if (!b || b.compania_id !== null || b.cuadrilla_id === null) return;
    await retirarDeCuadrilla(b.cuadrilla_id, b.bombero_id);
  }

  async function soltarEnCrearCuadrilla(e: DragEvent): Promise<void> {
    e.preventDefault();
    destinoHover = null;
    const item = leerArrastrado(e);
    arrastrando = null;
    await crearCuadrillaInline(item ?? undefined);
  }
</script>

<svelte:window bind:innerWidth={anchoVentana} />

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
          placeholder="Nombre, Nº bombero o cargo (ej. 43)…"
          value={consultaPadron}
          oninput={(ev) => buscarEnPadron((ev.target as HTMLInputElement).value)}
          onkeydown={tecladoCar}
          autocomplete="off"
          data-testid="input-inline-car"
        />
        <button type="submit" class="btn-base btn-primario px-2.5 text-xs" disabled={guardandoCar || !consultaPadron.trim()}>
          Guardar
        </button>
      </div>
      {#if sugerenciasPadron.length > 0}
        <div class="max-h-32 overflow-y-auto divide-y divide-suave rounded border border-suave bg-superficie text-xs">
          {#each sugerenciasPadron as v, idx (v.numero_servicio)}
            <button
              type="button"
              class="w-full px-2 py-1.5 text-left hover:bg-superficie-alt flex items-center justify-between gap-2 cursor-pointer {indiceSugPadron === idx ? 'bg-superficie-alt ring-1 ring-inset ring-accion' : ''}"
              onclick={() => caracterizar(dispositivoId, { numero_servicio: v.numero_servicio })}
            >
              <span class="truncate">
                <strong class="font-mono">#{v.numero_servicio}</strong>
                {#if v.codigo_oficial}<span class="px-1 py-0.2 rounded font-mono font-bold bg-accion/15 text-accion ml-1">{v.codigo_oficial}</span>{/if}
                {v.nombre}
              </span>
              <span class="text-[10px] text-secundario shrink-0">{v.rango} · {v.compania_nombre_corto ?? 'Comandancia'}</span>
            </button>
          {/each}
        </div>
      {/if}
    </form>
  {/if}
{/snippet}

{#snippet tarjetaNoIdentificado(n: Nodo)}
  {@const claveId = n.node_id_texto ?? String(n.node_id)}
  {@const alarma = n.estado === 'mayday' || n.estado === 'cancelado_bombero'}
  <div
    class="p-2.5 space-y-1.5 {alarma ? 'bg-mayday-fondo' : ''}"
    data-testid="fila-no-identificado"
    data-node-id={n.node_id_texto}
  >
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2 text-xs min-w-0">
        <StatusIcon estado="no_identificado" />
        <span class="font-mono font-bold text-primario">{n.node_id_texto}</span>
        <StatusBadge estado={n.estado === 'ok' ? 'no_identificado' : n.estado} bat={n.bat_pct} temp={n.temp_c} />
        <span class="text-secundario">hace {edad(segundosDesde(n.ultimo_contacto))}</span>
      </div>
      <div class="flex items-center gap-1.5 shrink-0">
        <button
          type="button"
          class="px-2.5 py-1 rounded-md text-[11px] font-bold bg-accion text-sobre-accion cursor-pointer"
          onclick={() => abrirModal({ tipo: 'identificar', node_id: n.node_id! })}
          data-testid="identificar-nodo"
        >
          Identificar nodo
        </button>
        <button
          type="button"
          class="px-2 py-1 rounded-md text-[11px] font-semibold border border-suave bg-superficie-alt hover:border-fuerte text-primario cursor-pointer disabled:opacity-50"
          disabled={procesandoNoId === claveId}
          onclick={() => marcarAjeno(n, !n.ajeno)}
          data-testid="marcar-ajeno"
        >
          {n.ajeno ? 'Deshacer ajeno' : 'Marcar ajeno'}
        </button>
      </div>
    </div>
    <div class="text-[11px] text-secundario">
      {n.posicion ? textoUtm(n.posicion.utm) : 'sin posición'}
      · Bat {n.bat_pct === null ? '—' : `${n.bat_pct}%`}
      · {n.rssi === null ? 'sin datos de radio' : `RSSI ${n.rssi} dBm · SNR ${n.snr ?? '—'} dB`}
      {#if n.pistas.length}
        · <strong class="text-primario" data-testid="pista-aviso">Pista: {textoPista(n.pistas[0], n.node_id_texto ?? '')}</strong>
      {/if}
    </div>
  </div>
{/snippet}

<div class="flex-1 min-h-0 flex flex-col overflow-hidden bg-lienzo" data-testid="panel-personal">
  <!-- Barra superior de filtros dinámicos (D92) y botón + Nueva cuadrilla -->
  <div class="px-3 sm:px-4 py-2.5 bg-superficie border-b border-suave flex flex-wrap items-center justify-between gap-2 shrink-0">
    <div class="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        class="px-2.5 py-1 rounded-full text-xs font-semibold border cursor-pointer {filtroEsp === 'Todas'
          ? 'bg-accion text-sobre-accion border-accion'
          : 'bg-superficie-alt text-secundario border-suave hover:text-primario'}"
        onclick={() => (filtroEsp = 'Todas')}
        data-testid="filtro-esp-todas"
      >
        Todas
      </button>
      {#each especialidadesFiltro as esp (esp.id)}
        <button
          type="button"
          class="px-2.5 py-1 rounded-full text-xs font-semibold border cursor-pointer {filtroEsp === esp.nombre
            ? 'bg-accion text-sobre-accion border-accion'
            : 'bg-superficie-alt text-secundario border-suave hover:text-primario'}"
          onclick={() => (filtroEsp = esp.nombre)}
          data-testid="filtro-esp"
        >
          {esp.nombre}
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
        placeholder="Buscar nodo, clave o nombre…"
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

  <!-- Split 2 columnas con slider dinámico: Izquierda Personal (No identificados + Comandancia + Compañías) · Derecha Tablero de Cuadrillas -->
  <div
    bind:this={splitEl}
    class="flex-1 min-h-0 flex flex-col lg:flex-row overflow-hidden"
  >
    <!-- Columna izquierda: Nodos no identificados + Personal por Comandancia y Compañía -->
    <section
      class="border-b lg:border-b-0 lg:border-r border-suave overflow-y-auto p-3 space-y-3 bg-superficie/40 {esDesktopSplit ? 'min-w-[280px] shrink-0' : 'w-full max-h-[48vh]'}"
      style={esDesktopSplit ? `flex: 0 0 ${layout.personalPct}%` : undefined}
      data-testid="columna-personal-companias"
    >
      {#if noIdentificados.length > 0}
        <div class="rounded-xl border-2 border-alerta bg-superficie overflow-hidden shadow-xs" data-testid="no-identificados">
          <div class="px-3 py-1.5 flex items-center justify-between text-xs font-bold bg-alerta-fondo text-alerta-texto border-b border-alerta/40">
            <span class="flex items-center gap-1.5">
              <StatusIcon estado="no_identificado" /> Nodos no identificados ({noIdentificados.length})
            </span>
            <span class="text-[11px] font-semibold">Resolución en PM</span>
          </div>
          <div class="divide-y divide-suave/60">
            {#each noIdentificados as n (n.node_id)}
              {@render tarjetaNoIdentificado(n)}
            {/each}
          </div>
        </div>
      {/if}

      {#if ajenos.length > 0}
        <div class="rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs" data-testid="ajenos">
          <button
            type="button"
            class="w-full px-3 py-2 flex items-center justify-between gap-2 text-xs font-semibold text-secundario hover:bg-superficie-alt cursor-pointer"
            onclick={() => (verAjenos = !verAjenos)}
            aria-expanded={verAjenos}
            data-testid="ver-ajenos"
          >
            <span>Ajenos ({ajenos.length}) · sus maydays se siguen mostrando</span>
            <span aria-hidden="true">{verAjenos ? '▾' : '▸'}</span>
          </button>
          {#if verAjenos}
            <div class="divide-y divide-suave/60 border-t border-suave/60">
              {#each ajenos as n (n.node_id)}
                {@render tarjetaNoIdentificado(n)}
              {/each}
            </div>
          {/if}
        </div>
      {/if}
      {#each gruposPersonal as g (g.clave)}
        {@const esDestinoSinCia = g.clave === 'sin_cia'}
        <div
          class="rounded-xl border border-suave bg-superficie overflow-hidden shadow-xs {esDestinoSinCia && destinoHover === 'sin_cia'
            ? 'ring-2 ring-accion'
            : ''}"
          ondragover={(e) => {
            if (!esDestinoSinCia) return;
            e.preventDefault();
            destinoHover = 'sin_cia';
          }}
          ondragleave={() => {
            if (esDestinoSinCia && destinoHover === 'sin_cia') destinoHover = null;
          }}
          ondrop={(e) => {
            if (esDestinoSinCia) void soltarEnSinCia(e);
          }}
          title={esDestinoSinCia ? 'Arrastra aquí desde una cuadrilla para dejar sin asignar' : undefined}
          role="group"
          aria-label={g.titulo}
          data-testid="bloque-compania"
        >
          <div
            class="px-3 py-1.5 flex items-center justify-between text-xs font-bold border-b border-suave/70"
            style="background-color: {g.color}; color: {textoSobreHex(g.color)}"
          >
            <span>{g.titulo}</span>
            <span class="px-1.5 py-0.5 rounded text-[11px]" style="background-color: {chipSobreHex(g.color)}">{g.items.length}</span>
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
                data-equipo={b.dispositivo_id ?? 'sin_equipo'}
              >
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-2 min-w-0">
                    <StatusIcon estado={b.estado} />
                    <div class="min-w-0">
                      <div class="flex items-center gap-1.5 flex-wrap">
                        {#if b.codigo_oficial}
                          <span class="px-1.5 py-0.5 rounded font-mono font-bold text-[11px] bg-superficie-alt border border-fuerte/40 text-primario">
                            ★ {b.codigo_oficial}
                          </span>
                        {/if}
                        <span class="text-xs truncate {b.caracterizado ? 'font-bold text-primario' : 'italic text-secundario'}">
                          {b.caracterizado ? b.nombre : `Nodo ${b.dispositivo_id} · Sin caracterizar`}
                        </span>
                        {#if b.dispositivo_id}
                          <span class="font-mono text-[10px] text-secundario">{b.dispositivo_id}</span>
                        {:else}
                          <StatusBadge estado="sin_equipo" secundaria />
                        {/if}
                        {#if cuActual}
                          <span class="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-accion/10 text-accion">
                            {cuActual.nombre}
                          </span>
                        {/if}
                      </div>
                      {#if b.especialidades.length > 0}
                        <div class="flex flex-wrap gap-1 mt-1">
                          {#each b.especialidades as esp}
                            <span class="px-1.5 py-0.2 rounded text-[10px] font-semibold bg-superficie-alt text-secundario border border-suave">
                              {abrevEsp.get(esp) ?? esp}
                            </span>
                          {/each}
                        </div>
                      {/if}
                    </div>
                  </div>

                  <div class="flex items-center gap-1 shrink-0">
                    {#if b.dispositivo_id}
                      <button
                        type="button"
                        class="px-2 py-1 rounded-md text-[11px] font-bold border border-suave bg-superficie-alt hover:border-accion text-primario cursor-pointer"
                        onclick={() => abrirEditorCar(b.dispositivo_id!)}
                      >
                        {b.caracterizado ? 'Editar' : '+ Nº servicio'}
                      </button>
                    {:else if libres.length > 0}
                      <button
                        type="button"
                        class="px-2 py-1 rounded-md text-[11px] font-bold border border-accion/50 bg-accion/10 text-accion cursor-pointer"
                        onclick={() => (promoviendoBombero = promoviendoBombero === b.bombero_id ? null : b.bombero_id)}
                        data-testid="btn-promover-wearable"
                      >
                        + Enlazar equipo
                      </button>
                    {/if}
                  </div>
                </div>

                {#if b.dispositivo_id}
                  {@render editorCaracterizacion(b.dispositivo_id)}
                {:else if promoviendoBombero === b.bombero_id}
                  <div class="mt-2 p-2 rounded-lg bg-superficie-alt border border-suave flex flex-wrap gap-1.5">
                    <span class="text-[11px] text-secundario w-full">Asignar wearable disponible (conserva cuadrilla y T_zona):</span>
                    {#each libres as eq (eq.dispositivo_id)}
                      <button
                        type="button"
                        class="px-2 py-1 rounded text-xs font-mono font-bold border border-suave bg-superficie hover:border-accion cursor-pointer"
                        onclick={() => promoverConWearable(b.bombero_id, eq.dispositivo_id!)}
                      >
                        {eq.dispositivo_id}
                      </button>
                    {/each}
                  </div>
                {/if}
              </div>
            {/each}
            {#if esDestinoSinCia}
              <div class="px-3 py-1.5 text-[10px] text-secundario border-t border-dashed border-suave">
                Arrastra aquí desde una cuadrilla para dejar sin asignar.
              </div>
            {/if}
          </div>
        </div>
      {:else}
        <p class="p-4 text-sm text-secundario">No hay personal que coincida con los filtros activos.</p>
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
                class="p-2.5 cursor-grab"
                draggable="true"
                ondragstart={(e) => onDragStartLibre(e, n.dispositivo_id!)}
                ondragend={onDragEnd}
                role="listitem"
                data-testid="tarjeta-libre"
              >
                <div class="flex items-center justify-between gap-2">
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
                {@render editorCaracterizacion(n.dispositivo_id!)}
              </div>
            {/each}
          </div>
        </div>
      {/if}
    </section>

    {#if esDesktopSplit}
      <DivisorPanel
        orientacion="horizontal"
        etiqueta="Ajustar ancho entre lista de personal y cuadrillas"
        valorActual={layout.personalPct}
        min={PERSONAL_MIN}
        max={PERSONAL_MAX}
        onmover={moverDivisorPersonal}
        onreset={resetPersonalPct}
      />
    {/if}

    <!-- Columna derecha: Tablero de Cuadrillas (creación y edición 100 % inline) -->
    <section class="flex-1 min-w-0 overflow-y-auto p-3 space-y-3 @container" data-testid="columna-cuadrillas">
      <div class="grid grid-cols-1 @[560px]:grid-cols-2 @[920px]:grid-cols-3 gap-3">
        {#each listaCuadrillas as c (c.id)}
          {@const miembros = c.miembros.map((id) => bomberoPorId.get(id)).filter((x): x is Bombero => x !== undefined)}
          {@const desplegada = c.desplegada_desde !== null}
          {@const enHover = destinoHover === `cuadrilla:${c.id}`}
          {@const sinNominar = c.sin_nominar ?? 0}
          {@const dotacion = c.dotacion_total ?? (miembros.length + sinNominar)}
          {@const sinTracking = c.sin_tracking_rf ?? miembros.every((m) => m.dispositivo_id === null)}
          {@const tieneMayday = miembros.some((m) => m.estado === 'mayday' || m.estado === 'cancelado_bombero')}
          <div
            class="rounded-xl border-2 p-3 flex flex-col gap-2.5 transition-colors {tieneMayday
              ? 'border-mayday bg-mayday-fondo/35'
              : enHover
                ? 'border-accion bg-accion/5'
                : c.alerta_t_zona
                  ? 'border-alerta bg-superficie'
                  : 'border-suave bg-superficie'}"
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
            <!-- Encabezado con edición inline de nombre y badge Sin tracking RF -->
            <div class="flex items-center justify-between gap-2">
              <div class="min-w-0 flex-1 flex items-center gap-1.5 flex-wrap">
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
                <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-superficie-alt text-primario border border-suave tabular-nums">
                  ×{dotacion}
                </span>
                {#if tieneMayday}
                  <span class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-mayday text-sobre-mayday">MAYDAY</span>
                {/if}
                {#if sinTracking && dotacion > 0}
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-bold bg-alerta-fondo text-alerta-texto border border-alerta/50"
                    data-testid="badge-sin-tracking-rf"
                  >
                    Sin tracking RF
                  </span>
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
                  class="w-8 h-8 rounded text-secundario hover:text-mayday-texto hover:bg-mayday-fondo font-bold cursor-pointer flex items-center justify-center"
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
                      <span class="w-1 h-4 rounded-full shrink-0" style="background-color: {m.compania_color}"></span>
                    {/if}
                    {#if m.codigo_oficial}
                      <span class="font-mono font-bold text-[11px] shrink-0">{m.codigo_oficial}</span>
                    {:else if m.dispositivo_id}
                      <span class="font-mono font-bold text-[11px] shrink-0">{m.dispositivo_id}</span>
                    {:else}
                      <span class="px-1 rounded text-[10px] font-semibold bg-superficie text-secundario border border-suave shrink-0">Sin equipo</span>
                    {/if}
                    <span class="truncate {m.caracterizado ? 'font-medium text-primario' : 'italic text-secundario'}">
                      {m.caracterizado ? m.nombre : 'Sin caracterizar'}
                    </span>
                  </div>
                  <button
                    type="button"
                    class="w-8 h-8 rounded text-secundario hover:text-primario font-bold cursor-pointer flex items-center justify-center"
                    title="Quitar de la cuadrilla"
                    onclick={() => retirarDeCuadrilla(c.id, m.bombero_id)}
                  >
                    ×
                  </button>
                </div>
              {:else}
                {#if sinNominar === 0}
                  <div class="py-3 text-center text-xs text-secundario border border-dashed border-suave rounded-lg">
                    Arrastra personal aquí o agrega personal sin equipo abajo
                  </div>
                {/if}
              {/each}
            </div>

            <!-- D93: Entrada dual inline (buscador nominal sin equipo + stepper sin_nominar) -->
            <div class="pt-2 border-t border-suave/70 space-y-1.5">
              <div class="flex items-center gap-1.5">
                <form
                  class="flex-1 flex gap-1 min-w-0"
                  onsubmit={(ev) => {
                    ev.preventDefault();
                    void enviarNominalCu(c.id);
                  }}
                >
                  <input
                    type="text"
                    class="campo py-1 text-xs flex-1 min-w-0"
                    placeholder="+ Sin equipo (nombre, Nº o cargo)…"
                    value={consultaNominalPorCu[c.id] ?? ''}
                    oninput={(ev) => buscarNominalCu(c.id, (ev.target as HTMLInputElement).value)}
                    disabled={agregandoNominalCu === c.id}
                    data-testid="input-nominal-cuadrilla"
                  />
                </form>
                <div class="flex items-center gap-1 shrink-0 bg-superficie-alt border border-suave rounded-lg px-1 py-0.5 text-xs" data-testid="stepper-sin-nominar">
                  <span class="text-[10px] text-secundario font-semibold">+N:</span>
                  <button
                    type="button"
                    class="w-8 h-8 rounded font-bold text-primario hover:bg-superficie disabled:opacity-35 cursor-pointer flex items-center justify-center"
                    disabled={sinNominar <= 0}
                    onclick={() => ajustarSinNominar(c, -1)}
                    aria-label="Restar sin nominar"
                  >
                    −
                  </button>
                  <span class="w-4 text-center font-mono font-bold tabular-nums">{sinNominar}</span>
                  <button
                    type="button"
                    class="w-8 h-8 rounded font-bold text-primario hover:bg-superficie cursor-pointer flex items-center justify-center"
                    onclick={() => ajustarSinNominar(c, 1)}
                    aria-label="Sumar sin nominar"
                  >
                    +
                  </button>
                </div>
              </div>
              {#if (sugerenciasNominalPorCu[c.id]?.length ?? 0) > 0}
                <div class="max-h-24 overflow-y-auto divide-y divide-suave rounded border border-suave bg-superficie text-xs">
                  {#each sugerenciasNominalPorCu[c.id] as v (v.numero_servicio)}
                    <button
                      type="button"
                      class="w-full px-2 py-1 text-left hover:bg-superficie-alt flex items-center justify-between gap-2 cursor-pointer"
                      onclick={() => incorporarNominal(c.id, { numero_servicio: v.numero_servicio })}
                    >
                      <span>
                        <strong class="font-mono">#{v.numero_servicio}</strong>
                        {#if v.codigo_oficial}<span class="px-1 py-0.2 rounded font-mono font-bold bg-accion/15 text-accion ml-1">{v.codigo_oficial}</span>{/if}
                        {v.nombre}
                      </span>
                      <span class="text-[10px] text-secundario">{v.rango} · {v.compania_nombre_corto ?? 'Comandancia'}</span>
                    </button>
                  {/each}
                </div>
              {/if}
            </div>
          </div>
        {/each}

        <!-- Tarjeta dropzone "+ Crear cuadrilla" -->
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
