<script lang="ts">
  // Panel 2: Asignación de personal y gestión de cuadrillas en tarjetas (D89).
  // * Columna izquierda: SOLO bomberos sin cuadrilla ("Sin asignar · en PM"). Cuando no hay ninguno,
  //   la columna se oculta para dar todo el ancho a las tarjetas y queda una barra receptora arriba.
  // * Tarjetas por cuadrilla: nombre, función/tarea, ubicación general (distancia/rumbo desde el PM +
  //   centroide UTM), despliegue/Rotar, mínimo D80 e integrantes con dispositivo_id, nombre y estado.
  // * Arrastrar y soltar + alternativa táctil ≥ 44–48 px ("Asignar" / "Mover"); confirmación rápida al
  //   mover desde una cuadrilla desplegada o a su líder.
  // * Si algún integrante tiene un mayday abierto, toda la tarjeta resalta en rojo de alarma.
  import { operar, textoError } from '../acciones';
  import type { Alarma, AvisoMinimo as TipoAviso, Bombero, Cuadrilla, Utm } from '../api/tipos';
  import { distanciaRumbo, duracion, edad, textoUtm } from '../formato';
  import { aUtm } from '../map/utm';
  import { solicitarMovimientoBombero } from '../movimiento_cuadrilla';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { alarmasOrdenadas, bomberos, cuadrillas, pmActual } from '../vista';
  import AvisoMinimo from './AvisoMinimo.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  const listaBomberos = $derived(bomberos(servidor.entidades));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  const pm = $derived(pmActual(servidor.entidades));
  const nMin = $derived(servidor.parametros?.n_min_cuadrilla ?? 1);

  const sinAsignar = $derived(listaBomberos.filter((b) => b.cuadrilla_id === null));

  let arrastrandoId = $state<number | null>(null);
  let zonaHover = $state<string | null>(null);
  let enviando = $state(false);

  function alarmasDe(c: Cuadrilla, miembros: Bombero[]): Alarma[] {
    const devIds = new Set(miembros.map((m) => m.dispositivo_id));
    return alarmas.filter(
      (a) =>
        (a.bombero_id !== null && c.miembros.includes(a.bombero_id)) ||
        (a.dispositivo_id !== null && devIds.has(a.dispositivo_id)),
    );
  }

  function tieneMaydayCuadrilla(c: Cuadrilla): boolean {
    const miembros = listaBomberos.filter((b) => b.cuadrilla_id === c.id);
    if (alarmasDe(c, miembros).length > 0) return true;
    return miembros.some((m) => m.estado === 'mayday' || m.estado === 'cancelado_bombero');
  }

  const cuadrillasOrdenadas = $derived.by(() => {
    return [...listaCuadrillas].sort((a, b) => {
      const am = tieneMaydayCuadrilla(a) ? 1 : 0;
      const bm = tieneMaydayCuadrilla(b) ? 1 : 0;
      return bm - am || a.orden - b.orden;
    });
  });

  function ubicacionGeneral(c: Cuadrilla, miembros: Bombero[]): string {
    const conPos = miembros.filter((m) => m.posicion !== null);
    if (conPos.length === 0) {
      return c.desplegada_desde ? 'Sin fix GNSS reciente' : 'En Puesto de Mando';
    }
    const primera = conPos[0].posicion!.utm;
    const mismaBanda = conPos.every(
      (m) => m.posicion!.utm.zona === primera.zona && m.posicion!.utm.letra === primera.letra,
    );
    let centroUtm: Utm;
    if (mismaBanda) {
      const este = Math.round(conPos.reduce((acc, m) => acc + m.posicion!.utm.este, 0) / conPos.length);
      const norte = Math.round(conPos.reduce((acc, m) => acc + m.posicion!.utm.norte, 0) / conPos.length);
      centroUtm = { zona: primera.zona, letra: primera.letra, este, norte };
    } else {
      const lat = conPos.reduce((acc, m) => acc + m.posicion!.lat, 0) / conPos.length;
      const lon = conPos.reduce((acc, m) => acc + m.posicion!.lon, 0) / conPos.length;
      const zona = servidor.parametros?.zona_utm ?? primera.zona;
      const hem = servidor.parametros?.hemisferio ?? 'S';
      const [este, norte] = aUtm(lat, lon, zona, hem);
      centroUtm = { zona, letra: primera.letra, este: Math.round(este), norte: Math.round(norte) };
    }
    if (pm) {
      const { metros, rumbo } = distanciaRumbo(pm.posicion.utm, centroUtm);
      return `${Math.round(metros)} m al ${rumbo} del PM · ${textoUtm(centroUtm)}`;
    }
    return textoUtm(centroUtm);
  }

  async function alternarDespliegue(c: Cuadrilla): Promise<void> {
    enviando = true;
    const desplegar = c.desplegada_desde === null;
    try {
      const r = await operar<{ aviso_minimo?: TipoAviso | null }>('POST', `/api/cuadrillas/${c.id}/${desplegar ? 'desplegar' : 'replegar'}`);
      if (!desplegar) avisar(`${c.nombre} replegada: el despliegue queda registrado.`, 'ok');
      else if (r.aviso_minimo)
        avisar(`${c.nombre} desplegada con ${r.aviso_minimo.integrantes} integrantes (mínimo ${r.aviso_minimo.minimo}). El aviso queda en la bitácora.`, 'warn');
      else avisar(`${c.nombre} desplegada.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }

  async function fijarLider(c: Cuadrilla, bomberoId: number): Promise<void> {
    if (c.lider_bombero_id === bomberoId) return;
    enviando = true;
    try {
      await operar('PATCH', `/api/cuadrillas/${c.id}`, { lider_bombero_id: bomberoId });
      avisar(`Líder de ${c.nombre} actualizado.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }

  async function reconocerAlarma(alarmaId: number): Promise<void> {
    enviando = true;
    try {
      await operar('POST', `/api/alarmas/${alarmaId}/reconocer`);
      avisar('Mayday reconocido.', 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }

  // --- Arrastrar y soltar -------------------------------------------------------------------------
  function alIniciarArrastre(e: DragEvent, bomberoId: number): void {
    arrastrandoId = bomberoId;
    if (e.dataTransfer) {
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', String(bomberoId));
    }
  }

  function alTerminarArrastre(): void {
    arrastrandoId = null;
    zonaHover = null;
  }

  function alPasarEncima(e: DragEvent, claveZona: string): void {
    e.preventDefault();
    if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
    zonaHover = claveZona;
  }

  function alSalirZona(claveZona: string): void {
    if (zonaHover === claveZona) zonaHover = null;
  }

  function leerBomberoArrastrado(e: DragEvent): number | null {
    if (arrastrandoId !== null) return arrastrandoId;
    const raw = e.dataTransfer?.getData('text/plain');
    if (!raw) return null;
    const n = Number(raw);
    return Number.isInteger(n) && n > 0 ? n : null;
  }

  async function soltarEnCuadrilla(e: DragEvent, destinoId: number | null): Promise<void> {
    e.preventDefault();
    const id = leerBomberoArrastrado(e);
    alTerminarArrastre();
    if (id !== null) await solicitarMovimientoBombero(id, destinoId);
  }

  function soltarEnNueva(e: DragEvent): void {
    e.preventDefault();
    const id = leerBomberoArrastrado(e);
    alTerminarArrastre();
    abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: id !== null ? [id] : [] });
  }
</script>

<div
  class="flex-1 min-h-0 flex flex-col lg:flex-row overflow-hidden bg-lienzo"
  data-testid="panel-cuadrillas"
>
  {#if sinAsignar.length > 0}
    <section
      class="w-full lg:w-[276px] shrink-0 bg-superficie border-b lg:border-b-0 lg:border-r border-suave p-3 flex flex-col gap-2.5 overflow-y-auto max-h-64 lg:max-h-none transition {zonaHover === 'pm'
        ? 'ring-2 ring-inset ring-accion bg-superficie-alt'
        : ''}"
      aria-label="Bomberos sin asignar en el Puesto de Mando"
      ondragover={(e) => alPasarEncima(e, 'pm')}
      ondragleave={() => alSalirZona('pm')}
      ondrop={(e) => soltarEnCuadrilla(e, null)}
      data-testid="columna-sin-asignar"
    >
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs font-bold uppercase tracking-wider text-secundario">Sin asignar · en PM</span>
        <span class="px-2 py-0.5 rounded-full text-xs font-bold bg-alerta-fondo text-alerta-texto">{sinAsignar.length}</span>
      </div>
      <p class="text-xs text-secundario">
        Equipos disponibles sin cuadrilla. Arrastra hacia una tarjeta o usa "Asignar".
      </p>

      <div class="space-y-2.5" role="list">
        {#each sinAsignar as b (b.bombero_id)}
          {@const enMayday = b.estado === 'mayday' || b.estado === 'cancelado_bombero'}
          <div
            role="listitem"
            class="rounded-xl border-[1.5px] p-2.5 flex flex-col gap-2 cursor-grab active:cursor-grabbing {enMayday
              ? 'border-mayday bg-mayday-fondo'
              : 'border-suave bg-lienzo hover:border-accion'} {arrastrandoId === b.bombero_id ? 'opacity-50' : ''}"
            draggable="true"
            ondragstart={(e) => alIniciarArrastre(e, b.bombero_id)}
            ondragend={alTerminarArrastre}
            data-testid="card-sin-asignar"
            data-bombero={b.bombero_id}
          >
            <div class="flex items-center justify-between gap-1.5 min-w-0">
              <div class="flex items-center gap-1.5 min-w-0">
                <span class="text-secundario font-bold select-none" aria-hidden="true">⋮⋮</span>
                <span class="font-mono text-[11px] font-bold px-1.5 py-0.5 rounded bg-superficie-alt border border-suave text-primario shrink-0">
                  {b.dispositivo_id}
                </span>
                <strong class="text-sm text-primario truncate">{b.nombre}</strong>
              </div>
              <div class="flex items-center gap-1 shrink-0">
                <StatusIcon estado={b.estado} />
                <StatusBadge estado={b.estado} bat={b.bat_pct} temp={b.temp_c} />
              </div>
            </div>
            <div class="text-xs text-secundario tabular-nums">
              En PM · Bat. {b.bat_pct !== null ? `${b.bat_pct}%` : '—'} · Latido {edad(segundosDesde(b.ultimo_contacto))}
            </div>
            <button
              type="button"
              class="btn-base btn-primario w-full text-sm"
              onclick={() => abrirModal({ tipo: 'mover_bombero', bombero_id: b.bombero_id })}
              data-testid="btn-asignar-bombero"
              data-bombero={b.bombero_id}
            >
              Asignar a cuadrilla…
            </button>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <section class="flex-1 min-w-0 p-3 sm:p-4 overflow-y-auto flex flex-col gap-3 @container">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="text-xs font-bold uppercase tracking-wider text-secundario">
        Cuadrillas ({cuadrillasOrdenadas.length}) · Arrastra dispositivos entre tarjetas o usa "Mover"
      </div>
      <button
        type="button"
        class="btn-base btn-primario text-sm shrink-0"
        onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [] })}
        data-testid="btn-nueva-cuadrilla-panel"
      >
        + Nueva cuadrilla
      </button>
    </div>

    {#if sinAsignar.length === 0}
      <div
        role="region"
        aria-label="Zona para devolver bomberos sin asignar al PM"
        class="px-3.5 py-2.5 rounded-xl border-[1.5px] border-dashed flex flex-wrap items-center justify-between gap-2 text-xs transition {zonaHover === 'pm-vacio'
          ? 'border-accion bg-superficie-alt text-primario'
          : 'border-suave bg-superficie text-secundario'}"
        ondragover={(e) => alPasarEncima(e, 'pm-vacio')}
        ondragleave={() => alSalirZona('pm-vacio')}
        ondrop={(e) => soltarEnCuadrilla(e, null)}
        data-testid="barra-sin-asignar-vacia"
      >
        <span>Todos los bomberos enlazados están asignados a una cuadrilla. Arrastra una fila aquí para devolverla al PM.</span>
        <span class="px-2 py-0.5 rounded-full font-bold bg-ok-fondo text-ok-texto shrink-0">0 sin asignar</span>
      </div>
    {/if}

    <div class="grid grid-cols-1 @[680px]:grid-cols-2 @[1060px]:grid-cols-3 gap-3 items-start" data-testid="grilla-cuadrillas">
      {#each cuadrillasOrdenadas as c (c.id)}
        {@const miembros = listaBomberos.filter((b) => b.cuadrilla_id === c.id)}
        {@const alarmasCuadrilla = alarmasDe(c, miembros)}
        {@const tieneMayday = alarmasCuadrilla.length > 0 || miembros.some((m) => m.estado === 'mayday' || m.estado === 'cancelado_bombero')}
        {@const alarmaPrincipal = alarmasCuadrilla[0] ?? null}
        {@const hayActiva = alarmasCuadrilla.some((a) => a.estado === 'activa')}
        {@const soloCancelada = tieneMayday && alarmasCuadrilla.length > 0 && alarmasCuadrilla.every((a) => a.estado === 'cancelada') && !miembros.some((m) => m.estado === 'mayday')}
        {@const desplegada = c.desplegada_desde !== null}
        {@const ubicacion = ubicacionGeneral(c, miembros)}

        <article
          class="rounded-xl overflow-hidden flex flex-col transition {tieneMayday
            ? `border-[3px] border-mayday ${soloCancelada ? 'border-dashed' : ''} bg-mayday-fondo shadow-lg`
            : 'border-2 border-suave bg-superficie'} {zonaHover === `c:${c.id}` ? 'ring-2 ring-accion' : ''}"
          ondragover={(e) => alPasarEncima(e, `c:${c.id}`)}
          ondragleave={() => alSalirZona(`c:${c.id}`)}
          ondrop={(e) => soltarEnCuadrilla(e, c.id)}
          data-testid="card-cuadrilla"
          data-cuadrilla={c.id}
          data-mayday={tieneMayday}
        >
          {#if tieneMayday}
            <div
              class="bg-mayday text-sobre-mayday px-3 py-2 flex flex-wrap items-center justify-between gap-2"
              data-testid="cinta-mayday-cuadrilla"
            >
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-2.5 h-2.5 rounded-full bg-sobre-mayday shrink-0 {hayActiva ? 'mayday-blink' : ''}"></span>
                <div class="min-w-0">
                  <div class="text-xs font-bold uppercase tracking-wide truncate">
                    {#if alarmaPrincipal?.estado === 'cancelada'}
                      CANCELADO POR BOMBERO
                    {:else if alarmaPrincipal?.estado === 'reconocida'}
                      MAYDAY RECONOCIDO
                    {:else}
                      MAYDAY ACTIVO
                    {/if}
                    {#if alarmaPrincipal}
                      · {alarmaPrincipal.dispositivo_id ?? alarmaPrincipal.node_id_texto} {alarmaPrincipal.nombre ?? ''}
                    {/if}
                  </div>
                  <div class="text-[11px] opacity-90">Alerta prioritaria visible también en Mapa Principal</div>
                </div>
              </div>
              {#if alarmaPrincipal}
                <div class="flex items-center gap-1.5 shrink-0">
                  {#if alarmaPrincipal.estado === 'activa'}
                    <button
                      type="button"
                      class="btn-base bg-superficie text-mayday-texto border border-suave px-3 text-xs font-bold"
                      disabled={enviando}
                      onclick={() => reconocerAlarma(alarmaPrincipal.id)}
                      data-testid="card-reconocer-mayday"
                    >
                      Reconocer
                    </button>
                  {/if}
                  <button
                    type="button"
                    class="btn-base bg-superficie text-primario border border-fuerte px-3 text-xs font-bold"
                    onclick={() => abrirModal({ tipo: 'cerrar_mayday', alarma_id: alarmaPrincipal.id })}
                    data-testid="card-cerrar-mayday"
                  >
                    Cerrar mayday
                  </button>
                </div>
              {/if}
            </div>
          {/if}

          <header class="px-3 py-2.5 border-b {tieneMayday ? 'border-mayday/50 bg-mayday-fondo' : 'border-suave bg-superficie-alt'} space-y-1">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-1.5 min-w-0">
                <h3 class="text-base font-bold text-primario">{c.nombre}</h3>
                <span class="px-2 py-0.5 rounded-full text-xs font-bold tabular-nums {desplegada ? 'bg-ok-fondo text-ok-texto' : 'bg-superficie text-secundario border border-suave'}">
                  {#if desplegada}
                    Desplegada · {duracion(segundosDesde(c.desplegada_desde))}
                  {:else}
                    Replegada en PM
                  {/if}
                </span>
                {#if c.alerta_t_zona}
                  <span class="px-2 py-0.5 rounded-full text-xs font-bold bg-alerta-fondo text-alerta-texto border border-alerta">
                    ⏱ Rotar
                  </span>
                {/if}
                {#if miembros.length < nMin}
                  <span class="px-2 py-0.5 rounded-full text-xs font-bold bg-alerta-fondo text-alerta-texto" title="Bajo mínimo recomendado (D80, sin bloqueo)">
                    {miembros.length}/{nMin} int.
                  </span>
                {:else}
                  <span class="px-2 py-0.5 rounded-full text-xs font-bold bg-ok-fondo text-ok-texto">{miembros.length} int.</span>
                {/if}
              </div>
            </div>

            <div class="text-xs font-semibold text-primario" data-testid="funcion-cuadrilla">
              Función: {c.tarea || 'Sin tarea definida'}
            </div>
            <div class="text-xs text-secundario" data-testid="ubicacion-cuadrilla">
              Ubicación general: <strong class="text-primario">{ubicacion}</strong>
            </div>
            {#if miembros.length < nMin}
              <div class="pt-0.5"><AvisoMinimo integrantes={miembros.length} minimo={nMin} /></div>
            {/if}
          </header>

          <div class="p-2.5 space-y-1.5 flex-1" role="list">
            {#each miembros as m (m.bombero_id)}
              {@const mMayday = m.estado === 'mayday' || m.estado === 'cancelado_bombero'}
              {@const esLider = c.lider_bombero_id === m.bombero_id}
              <div
                role="listitem"
                class="rounded-lg border px-2 py-1.5 flex flex-wrap sm:flex-nowrap items-center justify-between gap-2 cursor-grab active:cursor-grabbing {mMayday
                  ? 'border-2 border-mayday bg-mayday-fondo'
                  : 'border-suave bg-superficie'} {arrastrandoId === m.bombero_id ? 'opacity-50' : ''}"
                draggable="true"
                ondragstart={(e) => alIniciarArrastre(e, m.bombero_id)}
                ondragend={alTerminarArrastre}
                data-testid="miembro-cuadrilla"
                data-bombero={m.bombero_id}
              >
                <div class="flex items-center gap-1.5 min-w-0 flex-1">
                  <span class="text-secundario font-bold select-none shrink-0" aria-hidden="true">⋮⋮</span>
                  <button
                    type="button"
                    class="min-w-[34px] min-h-[44px] flex items-center justify-center text-base cursor-pointer shrink-0 {esLider ? 'text-alerta-texto' : 'text-secundario hover:text-primario'}"
                    title={esLider ? 'Líder actual de la cuadrilla' : 'Designar como líder de cuadrilla'}
                    disabled={enviando}
                    onclick={() => fijarLider(c, m.bombero_id)}
                    data-testid="btn-lider-{m.bombero_id}"
                  >
                    {esLider ? '★' : '☆'}
                  </button>
                  <span class="font-mono text-[11px] font-bold px-1.5 py-0.5 rounded bg-superficie-alt border border-suave text-primario shrink-0">
                    {m.dispositivo_id}
                  </span>
                  <span class="text-sm truncate {mMayday ? 'font-bold text-mayday-texto' : 'font-semibold text-primario'}">{m.nombre}</span>
                  <span class="flex items-center gap-1 shrink-0">
                    <StatusIcon estado={m.estado} />
                    <StatusBadge estado={m.estado} bat={m.bat_pct} temp={m.temp_c} />
                    {#each m.insignias as i (i)}<StatusBadge estado={i} bat={m.bat_pct} temp={m.temp_c} secundaria />{/each}
                  </span>
                </div>

                <div class="flex items-center gap-2 shrink-0">
                  <span class="hidden sm:inline text-xs text-secundario tabular-nums">
                    {m.bat_pct !== null ? `${m.bat_pct}%` : '—'} · {edad(segundosDesde(m.ultimo_contacto))}
                  </span>
                  <button
                    type="button"
                    class="btn-base btn-secundario px-2.5 text-xs"
                    onclick={() => abrirModal({ tipo: 'mover_bombero', bombero_id: m.bombero_id })}
                    data-testid="btn-mover-bombero"
                    data-bombero={m.bombero_id}
                  >
                    Mover
                  </button>
                </div>
              </div>
            {:else}
              <p class="p-3 text-xs text-secundario">Sin integrantes asignados. Arrastra bomberos aquí o pulsa "+ Asignar".</p>
            {/each}
          </div>

          <footer class="px-3 py-2 border-t {tieneMayday ? 'border-mayday/50 bg-mayday-fondo' : 'border-suave bg-superficie'} flex flex-wrap items-center justify-between gap-2">
            <div class="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                class="btn-base btn-secundario px-3 text-xs"
                onclick={() => abrirModal({ tipo: 'cuadrilla', destino: c.id, preseleccion: [] })}
                data-testid="card-asignar-{c.id}"
              >
                + Asignar
              </button>
              <button
                type="button"
                class="btn-base btn-secundario px-3 text-xs"
                onclick={() => abrirModal({ tipo: 'cuadrilla', destino: c.id, preseleccion: [] })}
                data-testid="card-editar-{c.id}"
              >
                Editar
              </button>
              <button
                type="button"
                class="btn-base btn-secundario px-3 text-xs"
                onclick={() => abrirModal({ tipo: 'disolver', cuadrilla_id: c.id })}
                data-testid="card-disolver-{c.id}"
              >
                Disolver
              </button>
            </div>
            <button
              type="button"
              class="btn-base {desplegada ? 'btn-secundario' : 'btn-primario'} px-3 text-xs"
              disabled={enviando}
              onclick={() => alternarDespliegue(c)}
              data-testid="card-desplegar-{c.id}"
            >
              {desplegada ? 'Replegar al PM' : 'Desplegar'}
            </button>
          </footer>
        </article>
      {/each}

      <button
        type="button"
        class="min-h-[160px] rounded-xl border-2 border-dashed p-5 flex flex-col items-center justify-center text-center gap-1.5 cursor-pointer transition {zonaHover === 'nueva'
          ? 'border-accion bg-superficie-alt text-primario'
          : 'border-fuerte bg-superficie text-secundario hover:border-accion hover:text-primario'}"
        onclick={() => abrirModal({ tipo: 'cuadrilla', destino: 'nueva', preseleccion: [] })}
        ondragover={(e) => alPasarEncima(e, 'nueva')}
        ondragleave={() => alSalirZona('nueva')}
        ondrop={soltarEnNueva}
        data-testid="drop-nueva-cuadrilla"
      >
        <span class="text-base font-bold text-primario">+ Nueva cuadrilla</span>
        <span class="text-xs">Suelta aquí un bombero o toca para armar una cuadrilla nueva</span>
      </button>
    </div>
  </section>
</div>
