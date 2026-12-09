<script lang="ts">
  // Tarjeta de inspección de un nodo elegido en el mapa o en la lista.
  // Muestra compañía (con acento de color), node_id, rango/código oficial, nombre + #numero_servicio,
  // cuadrilla, especialidades, telemetría y caracterización inline por Nº servicio (sin exigir cuadrilla,
  // sin datos médicos).
  import { operar, textoError } from '../acciones';
  import { obtener } from '../api/cliente';
  import type { Bombero, Nodo, VoluntarioPadron } from '../api/tipos';
  import { edad, textoPista, textoUtm } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas } from '../vista';
  import StatusBadge from './StatusBadge.svelte';

  interface Props {
    clave: string;
    oncerrar: () => void;
  }
  let { clave, oncerrar }: Props = $props();

  const entidad = $derived(servidor.entidades[clave] as Bombero | Nodo | undefined);
  const titulo = $derived.by(() => {
    const e = entidad;
    if (!e) return '';
    if (e.tipo === 'bombero') {
      if (e.dispositivo_id === null) return `${e.nombre} (Sin equipo)`;
      return e.caracterizado ? `${e.nombre} (${e.dispositivo_id})` : `Nodo ${e.dispositivo_id} · Sin caracterizar`;
    }
    if (e.tipo === 'no_identificado') return `${e.node_id_texto} · no identificado`;
    if (e.tipo === 'sin_enlazar') return `Nodo ${e.dispositivo_id} · Sin caracterizar`;
    return `${e.dispositivo_id} · ${e.tipo_dispositivo === 'gateway' ? 'gateway (PM)' : 'repetidor'}`;
  });
  const cuadrillaObj = $derived.by(() => {
    const e = entidad;
    if (e?.tipo !== 'bombero' || e.cuadrilla_id === null) return null;
    return cuadrillas(servidor.entidades).find((x) => x.id === e.cuadrilla_id) ?? null;
  });
  const cuadrilla = $derived(
    cuadrillaObj ? (cuadrillaObj.tarea ? `${cuadrillaObj.nombre} · ${cuadrillaObj.tarea}` : cuadrillaObj.nombre) : null,
  );
  const miembrosCuadrilla = $derived.by(() => {
    if (!cuadrillaObj) return [];
    const todos = bomberos(servidor.entidades);
    return cuadrillaObj.miembros.map((id) => todos.find((b) => b.bombero_id === id)).filter((x): x is Bombero => x !== undefined);
  });

  let enviando = $state(false);
  let editandoCar = $state(false);
  let consultaCar = $state('');
  let sugerencias = $state<VoluntarioPadron[]>([]);

  $effect(() => {
    // Al cambiar la tarjeta seleccionada, resetear el editor inline.
    clave;
    editandoCar = false;
    consultaCar = '';
    sugerencias = [];
  });

  async function buscarPadron(q: string): Promise<void> {
    consultaCar = q;
    if (!q.trim()) {
      sugerencias = [];
      return;
    }
    try {
      const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(q.trim())}&limite=6`);
      sugerencias = r.voluntarios;
    } catch {
      sugerencias = [];
    }
  }

  async function guardarCaracterizacion(dispositivoId: string, opts: { numero_servicio?: number; nombre?: string }): Promise<void> {
    enviando = true;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(dispositivoId)}/caracterizar`, opts);
      avisar(`Nodo ${dispositivoId} caracterizado.`, 'ok');
      editandoCar = false;
      consultaCar = '';
      sugerencias = [];
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      enviando = false;
    }
  }

  async function enviarCaracterizacion(dispositivoId: string): Promise<void> {
    const q = consultaCar.trim();
    if (!q) return;
    if (/^\d+$/.test(q)) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: Number(q) });
    } else if (sugerencias.length === 1) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: sugerencias[0].numero_servicio });
    } else {
      await guardarCaracterizacion(dispositivoId, { nombre: q });
    }
  }

  async function marcarAjeno(n: Nodo, ajeno: boolean): Promise<void> {
    enviando = true;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(n.node_id_texto ?? String(n.node_id))}/ajeno`, { ajeno });
      avisar(
        ajeno
          ? `${n.node_id_texto} marcado como ajeno: pasa a "Ajenos". Sus maydays se siguen mostrando.`
          : `${n.node_id_texto} vuelve a "No identificados".`,
        'ok',
      );
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }
</script>

{#if entidad}
  {@const e = entidad}
  <div class="absolute bottom-3 left-3 z-10 bg-superficie border-2 border-fuerte rounded-xl p-3 shadow-lg w-80 text-xs max-h-[calc(100%-1.5rem)] overflow-y-auto" data-testid="tarjeta-inspeccion">
    <div class="flex items-center justify-between gap-2 mb-1">
      <div class="flex items-center gap-2 min-w-0">
        {#if e.tipo === 'bombero' && e.compania_color}
          <span class="w-3 h-3 rounded-full shrink-0 border border-fuerte/40" style="background-color: {e.compania_color}" title={e.compania_nombre ?? ''}></span>
        {/if}
        <span class="font-bold text-sm text-primario truncate">{titulo}</span>
      </div>
      <button type="button" class="text-secundario hover:text-primario font-bold w-11 h-11 -mr-2 -my-2 cursor-pointer shrink-0" onclick={oncerrar} aria-label="Cerrar">✕</button>
    </div>

    <div class="text-secundario space-y-1">
      {#if e.estado !== 'ok'}
        <div class="flex flex-wrap gap-1 pb-0.5">
          <StatusBadge estado={e.estado} bat={e.bat_pct} temp={e.temp_c} />
          {#each e.insignias as i (i)}<StatusBadge estado={i} bat={e.bat_pct} temp={e.temp_c} secundaria />{/each}
        </div>
      {/if}

      {#if e.tipo === 'bombero'}
        <div class="flex flex-wrap items-center gap-1.5">
          {#if e.compania_nombre}
            <span class="font-semibold text-primario">{e.compania_nombre}</span>
          {/if}
          {#if e.codigo_oficial}
            <span class="px-1.5 py-0.5 rounded font-mono font-bold text-[11px] bg-superficie-alt border border-fuerte/50 text-primario">
              ★ {e.codigo_oficial}
            </span>
          {/if}
          {#if e.rango}
            <span>· {e.rango}</span>
          {/if}
          {#if e.numero_servicio}
            <span class="font-mono text-primario">#{e.numero_servicio}</span>
          {/if}
        </div>

        {#if e.especialidades.length > 0}
          <div class="flex flex-wrap gap-1 pt-0.5">
            {#each e.especialidades as esp (esp)}
              <span class="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-superficie-alt border border-suave text-primario">{esp}</span>
            {/each}
          </div>
        {/if}

        <div>Cuadrilla: <strong class="text-primario">{cuadrilla ?? 'Sin asignar · en PM'}{e.lider ? ' (líder)' : ''}</strong></div>
        {#if cuadrillaObj && (miembrosCuadrilla.length > 0 || (cuadrillaObj.sin_nominar ?? 0) > 0)}
          <div class="mt-1 p-1.5 rounded-lg bg-superficie-alt border border-suave/80 space-y-0.5" data-testid="tarjeta-dotacion-cuadrilla">
            <div class="text-[11px] font-bold text-primario">
              Dotación {cuadrillaObj.nombre}: {cuadrillaObj.dotacion_total ?? (miembrosCuadrilla.length + (cuadrillaObj.sin_nominar ?? 0))}
              {#if (cuadrillaObj.sin_wearable ?? 0) > 0}
                <span class="font-normal text-secundario">({cuadrillaObj.con_wearable ?? 0} RF · {cuadrillaObj.sin_wearable} sin equipo)</span>
              {/if}
            </div>
            {#each miembrosCuadrilla as mc (mc.bombero_id)}
              <div class="text-[11px] flex items-center justify-between gap-1">
                <span class="truncate text-primario">
                  {mc.lider ? '★ ' : ''}{mc.codigo_oficial ? `${mc.codigo_oficial} · ` : ''}{mc.nombre}
                </span>
                <span class="font-mono text-[10px] text-secundario shrink-0">{mc.dispositivo_id ?? 'Sin equipo'}</span>
              </div>
            {/each}
            {#if (cuadrillaObj.sin_nominar ?? 0) > 0}
              <div class="text-[11px] italic text-secundario">+{cuadrillaObj.sin_nominar} integrante(s) sin nominar</div>
            {/if}
          </div>
        {/if}
      {/if}

      <div>UTM: <strong class="text-primario">{e.posicion ? textoUtm(e.posicion.utm) : 'sin posición'}</strong>{#if e.tipo === 'infra' && e.posicion_fuente}&nbsp;<span class="text-[11px]">({e.posicion_fuente === 'manual' ? 'manual' : 'GNSS'})</span>{/if}</div>
      <div data-testid="tarjeta-tiempos">
        Último contacto: <strong class="text-primario">{e.ultimo_contacto ? `hace ${edad(segundosDesde(e.ultimo_contacto))}` : 'nunca'}</strong>
        · Posición:
        <strong class="text-primario">
          {#if !e.posicion}—{:else if e.posicion.ts === null}antigüedad desconocida{:else}hace {edad(segundosDesde(e.posicion.ts))}{/if}
        </strong>
      </div>
      <div>
        Bat: <strong class="text-primario">{e.alimentacion_externa ? 'alimentación externa' : e.bat_pct === null ? '—' : `${e.bat_pct}%`}</strong>
        · Temp: <strong class="text-primario">{e.temp_c === null ? '—' : `${Math.round(e.temp_c)} °C`}</strong>
        {#if e.modo}· Modo: <strong class="text-primario">{e.modo}</strong>{/if}
      </div>
      <div>
        Enlace: {e.rssi === null ? 'sin datos de radio' : `RSSI ${e.rssi} dBm · SNR ${e.snr ?? '—'} dB (${e.hops ?? '—'} saltos)`}
      </div>
      {#if e.tipo === 'no_identificado'}
        {#each e.pistas as p (p.dispositivo_id)}
          <div class="font-semibold text-primario" data-testid="pista-tarjeta">Pista: {textoPista(p, e.node_id_texto ?? '')}.</div>
        {/each}
        {#if e.ajeno}<div class="font-semibold text-primario">Marcado como ajeno.</div>{/if}
      {/if}
    </div>

    <!-- Caracterización inline por Nº servicio o nombre (sin exigir cuadrilla) -->
    {#if (e.tipo === 'bombero' || e.tipo === 'sin_enlazar') && e.dispositivo_id}
      {#if editandoCar}
        <form
          class="mt-2.5 p-2 rounded-lg bg-superficie-alt border border-suave space-y-1.5"
          onsubmit={(ev) => {
            ev.preventDefault();
            void enviarCaracterizacion(e.dispositivo_id!);
          }}
          data-testid="form-caracterizar-inline"
        >
          <div class="flex gap-1.5">
            <input
              type="text"
              class="campo text-xs py-1.5 flex-1 min-w-0"
              placeholder="Nº servicio o nombre…"
              value={consultaCar}
              oninput={(ev) => buscarPadron((ev.target as HTMLInputElement).value)}
              autocomplete="off"
              data-testid="input-caracterizar-inline"
            />
            <button type="submit" class="btn-base btn-primario px-2.5 text-xs" disabled={enviando || !consultaCar.trim()} data-testid="btn-guardar-caracterizar">
              Guardar
            </button>
          </div>
          {#if sugerencias.length > 0}
            <div class="max-h-32 overflow-y-auto divide-y divide-suave rounded border border-suave bg-superficie">
              {#each sugerencias as v (v.numero_servicio)}
                <button
                  type="button"
                  class="w-full px-2 py-1.5 text-left hover:bg-superficie-alt flex items-center justify-between gap-2 cursor-pointer"
                  onclick={() => guardarCaracterizacion(e.dispositivo_id!, { numero_servicio: v.numero_servicio })}
                >
                  <span class="truncate">
                    <strong class="font-mono">#{v.numero_servicio}</strong> {v.nombre}
                  </span>
                  <span class="text-[10px] text-secundario shrink-0">{v.rango} · {v.compania_nombre_corto ?? ''}</span>
                </button>
              {/each}
            </div>
          {/if}
          <div class="flex justify-end">
            <button type="button" class="text-[11px] text-secundario hover:text-primario cursor-pointer" onclick={() => (editandoCar = false)}>Cancelar</button>
          </div>
        </form>
      {/if}
    {/if}

    {#if e.tipo === 'bombero' && e.dispositivo_id}
      {@const dispId = e.dispositivo_id}
      <div class="mt-2.5 grid grid-cols-2 gap-2">
        <button
          type="button"
          class="btn-base btn-primario col-span-2 text-xs"
          onclick={() => (editandoCar = !editandoCar)}
          data-testid="btn-caracterizar-tarjeta"
        >
          {e.caracterizado ? 'Editar Nº servicio / Voluntario' : 'Caracterizar Nº servicio'}
        </button>
        <button type="button" class="btn-base btn-secundario text-xs" onclick={() => abrirModal({ tipo: 'cambiar_equipo', dispositivo_id: dispId })} data-testid="cambiar-equipo">
          Cambiar equipo
        </button>
        <button type="button" class="btn-base btn-secundario text-xs" onclick={() => abrirModal({ tipo: 'quitar', dispositivo_id: dispId })} data-testid="quitar">
          Quitar
        </button>
      </div>
    {:else if e.tipo === 'sin_enlazar' && e.dispositivo_id}
      <button
        type="button"
        class="btn-base btn-primario w-full mt-2.5 text-xs"
        onclick={() => (editandoCar = !editandoCar)}
        data-testid="enlazar-ahora-tarjeta"
      >
        Caracterizar Nº servicio
      </button>
    {:else if e.tipo === 'no_identificado'}
      <div class="mt-2.5 grid grid-cols-2 gap-2">
        <button type="button" class="btn-base btn-primario text-sm" onclick={() => abrirModal({ tipo: 'identificar', node_id: e.node_id! })} data-testid="identificar-nodo">
          Identificar nodo
        </button>
        <button type="button" class="btn-base btn-secundario text-sm" disabled={enviando} onclick={() => marcarAjeno(e, !e.ajeno)} data-testid="marcar-ajeno">
          {e.ajeno ? 'Deshacer ajeno' : 'Marcar ajeno'}
        </button>
      </div>
    {:else if e.tipo === 'infra' && e.dispositivo_id}
      <button
        type="button"
        class="btn-base btn-secundario w-full mt-2.5 text-sm"
        onclick={() => abrirModal(e.tipo_dispositivo === 'gateway' ? { tipo: 'pm' } : { tipo: 'infra_pos', dispositivo_id: e.dispositivo_id! })}
        data-testid="editar-posicion-infra"
      >
        {e.tipo_dispositivo === 'gateway' ? 'Corregir posición del PM' : 'Editar posición manual'}
      </button>
    {/if}
  </div>
{/if}
