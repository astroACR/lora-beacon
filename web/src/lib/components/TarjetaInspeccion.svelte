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
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas } from '../vista';
  import StatusBadge from './StatusBadge.svelte';

  interface Props {
    clave: string;
    oncerrar: () => void;
    oncentrar?: (lat: number, lon: number) => void;
  }
  let { clave, oncerrar, oncentrar }: Props = $props();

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
  let ultimaConsulta = $state('');
  let sugerencias = $state<VoluntarioPadron[]>([]);
  const p2Activa = $derived(servidor.pantallasSecundarias > 0);

  $effect(() => {
    // Al cambiar la tarjeta seleccionada, resetear el editor inline.
    clave;
    editandoCar = false;
    consultaCar = '';
    ultimaConsulta = '';
    sugerencias = [];
  });

  async function buscarPadron(q: string): Promise<void> {
    consultaCar = q;
    const limpio = q.trim();
    if (!limpio) {
      ultimaConsulta = '';
      sugerencias = [];
      return;
    }
    try {
      const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(limpio)}&limite=6`);
      ultimaConsulta = limpio;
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
      ultimaConsulta = '';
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
    let lista = sugerencias;
    if (lista.length === 0 || q !== ultimaConsulta) {
      try {
        const r = await obtener<{ voluntarios: VoluntarioPadron[] }>(`/api/padron?q=${encodeURIComponent(q)}&limite=6`);
        lista = r.voluntarios;
      } catch {
        lista = [];
      }
    }
    const qNorm = q.toLowerCase();
    const exactaNum = /^\d+$/.test(q) ? lista.find((v) => v.numero_servicio === Number(q)) : undefined;
    const exactaCargo = lista.find((v) => v.codigo_oficial?.toLowerCase() === qNorm);
    if (exactaNum) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: exactaNum.numero_servicio });
    } else if (exactaCargo) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: exactaCargo.numero_servicio });
    } else if (lista.length === 1) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: lista[0].numero_servicio });
    } else if (/^\d+$/.test(q)) {
      await guardarCaracterizacion(dispositivoId, { numero_servicio: Number(q) });
    } else {
      await guardarCaracterizacion(dispositivoId, { nombre: q });
    }
  }

  function irAPersonal(): void {
    if (p2Activa) {
      avisar('Gestiona los nodos no identificados en la pantalla Personal (Pantalla 2).', 'info');
      return;
    }
    oncerrar();
    sesion.pantalla = 'cuadrillas';
  }
</script>

{#if entidad}
  {@const e = entidad}
  <div class="relative bg-superficie border border-suave rounded-xl p-3 shadow-lg w-80 text-xs max-h-[56vh] overflow-y-auto" data-testid="tarjeta-inspeccion">
    <div class="flex items-center justify-between gap-2 mb-1">
      <div class="flex items-center gap-2 min-w-0">
        {#if e.tipo === 'bombero' && e.compania_color}
          <span class="w-1 h-4 rounded-full shrink-0" style="background-color: {e.compania_color}" title={e.compania_nombre ?? ''}></span>
        {/if}
        <span class="font-bold text-sm text-primario truncate">{titulo}</span>
      </div>
      <div class="flex items-center gap-1 shrink-0">
        {#if oncentrar && e.posicion}
          <button
            type="button"
            class="px-2 h-7 rounded-md border border-suave bg-superficie-alt text-[11px] font-semibold text-primario hover:border-accion cursor-pointer"
            onclick={() => oncentrar(e.posicion!.lat, e.posicion!.lon)}
            title="Centrar mapa en este nodo"
            data-testid="centrar-nodo"
          >
            Centrar
          </button>
        {/if}
        <button type="button" class="text-secundario hover:text-primario font-bold w-8 h-8 -mr-1 -my-1 cursor-pointer shrink-0 flex items-center justify-center" onclick={oncerrar} aria-label="Cerrar">✕</button>
      </div>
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
              placeholder="Nombre, Nº bombero o cargo (ej. 43)…"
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
                    <strong class="font-mono">#{v.numero_servicio}</strong>
                    {#if v.codigo_oficial}<span class="font-mono font-bold text-accion ml-1">{v.codigo_oficial}</span>{/if}
                    {v.nombre}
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
        <button
          type="button"
          class="btn-base btn-secundario col-span-2 text-xs"
          onclick={() => abrirModal({ tipo: 'cuadrilla', destino: e.cuadrilla_id ?? 'nueva', preseleccion: [e.bombero_id] })}
          data-testid="asignar-cuadrilla"
        >
          Asignar / Cambiar cuadrilla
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
      <button
        type="button"
        class="btn-base btn-primario w-full mt-2.5 text-xs"
        onclick={irAPersonal}
        data-testid="ir-resolver-personal"
      >
        {p2Activa ? 'Gestionar en Pantalla 2 (Personal)' : 'Resolver en Personal →'}
      </button>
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
