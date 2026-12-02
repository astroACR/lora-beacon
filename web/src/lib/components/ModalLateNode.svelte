<script lang="ts">
  // Nodo sin enlazar en la vista operativa (SW-ASG-05, D32): se enlaza ahí mismo, con el nombre
  // escrito en el momento (SW-ASG-02), y sale en una cuadrilla nueva, nunca solo.
  // * A11: cualquier bombero enlazado puede ser compañero (no solo los que están en el PM).
  // * Bajo N_mín_cuadrilla, aviso sin bloqueo (D74, D80). Nadie sale solo: hace falta al menos un
  //   compañero.
  // * "Enlazar y armar" deja la cuadrilla replegada; "Enlazar y desplegar" la despliega en la misma
  //   acción (D82). El servidor registra todo en la bitácora.
  // * El líder puede ser el bombero recién enlazado o un compañero (pedido del autor al revisar P5).
  import { operar, textoError } from '../acciones';
  import type { AvisoMinimo as TipoAviso, Nodo } from '../api/tipos';
  import { edad } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas } from '../vista';
  import AvisoMinimo from './AvisoMinimo.svelte';
  import Modal from './Modal.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    dispositivo_id: string;
  }
  let { dispositivo_id }: Props = $props();

  const nodo = $derived(servidor.entidades[`sin_enlazar:${dispositivo_id}`] as Nodo | undefined);
  const lista = $derived(bomberos(servidor.entidades));
  const todas = $derived(cuadrillas(servidor.entidades));
  const nombreDe = $derived(new Map(todas.map((c) => [c.id, c.nombre])));
  const nMin = $derived(servidor.parametros?.n_min_cuadrilla ?? 1);

  function sugerirNombre(): string {
    const usados = new Set(todas.map((c) => c.nombre));
    let n = todas.length + 1;
    while (usados.has(`C${n}`)) n++;
    return `C${n}`;
  }

  let nombreBombero = $state('');
  let nombreCuadrilla = $state(sugerirNombre());
  let tarea = $state('');
  let companeros = $state<number[]>([]);
  // 'nuevo': el bombero que se enlaza ahora (aún no tiene id hasta que el servidor lo crea).
  let lider = $state<number | 'nuevo' | null>(null);
  let enviando = $state(false);
  const puede = $derived(!enviando && nombreBombero.trim() !== '' && nombreCuadrilla.trim() !== '' && companeros.length > 0);

  function alternar(id: number): void {
    if (companeros.includes(id)) {
      companeros = companeros.filter((b) => b !== id);
      if (lider === id) lider = companeros[0] ?? null;
    } else {
      companeros = [...companeros, id];
      if (lider === null) lider = id;
    }
  }

  async function enlazar(desplegar: boolean): Promise<void> {
    if (!puede) return;
    enviando = true;
    const nombre = nombreBombero.trim();
    let bomberoId: number;
    try {
      const r = await operar<{ bombero_id: number }>('POST', '/api/enlaces', { dispositivo_id, nombre });
      bomberoId = r.bombero_id;
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
      return;
    }
    try {
      const r = await operar<{ aviso_minimo: TipoAviso | null }>('POST', '/api/cuadrillas', {
        nombre: nombreCuadrilla.trim(),
        tarea: tarea.trim() || null,
        miembros: [...companeros, bomberoId],
        lider_bombero_id: lider === 'nuevo' ? bomberoId : lider,
        desplegar,
      });
      const accion = desplegar ? 'enlazado y desplegado en' : 'enlazado y asignado a';
      avisar(`Nodo ${dispositivo_id} (${nombre}) ${accion} ${nombreCuadrilla.trim()}.`, r.aviso_minimo ? 'warn' : 'ok');
    } catch (e) {
      // El enlace ya quedó: la persona aparece en "Sin asignar · en PM", no desplegada.
      avisar(`${dispositivo_id} quedó enlazado con ${nombre}, pero sin cuadrilla: ${textoError(e)} Ármala con "Armar cuadrilla".`, 'danger');
    }
    cerrarModal();
  }
</script>

<Modal titulo="Enlazar Nodo Tardío ({dispositivo_id})" oncerrar={cerrarModal} testid="modal-nodo-tardio" ancho="xl">
  <p class="text-xs text-secundario mb-4">
    Regla operativa (SW-ASG-05): un bombero que llega después se enlaza en el momento y sale en una cuadrilla nueva, nunca solo.
  </p>

  {#if nodo}
    <div class="flex flex-wrap items-center gap-2 mb-3 text-xs text-secundario">
      <span>Último contacto: <strong class="text-primario">{nodo.ultimo_contacto ? `hace ${edad(segundosDesde(nodo.ultimo_contacto))}` : 'nunca'}</strong></span>
      <span>· Batería: <strong class="text-primario">{nodo.bat_pct === null ? '—' : `${nodo.bat_pct}%`}</strong></span>
      {#if nodo.estado !== 'ok'}<StatusBadge estado={nodo.estado} bat={nodo.bat_pct} temp={nodo.temp_c} />{/if}
    </div>
  {/if}

  <div class="space-y-3">
    <div>
      <label class="block text-xs font-bold text-secundario mb-1" for="tardio-nombre">Nombre del bombero (texto libre)</label>
      <input id="tardio-nombre" type="text" class="campo" placeholder="Ej. R. Valenzuela" bind:value={nombreBombero} autocomplete="off" data-testid="tardio-nombre" />
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="tardio-cuadrilla">Cuadrilla nueva</label>
        <input id="tardio-cuadrilla" type="text" class="campo" bind:value={nombreCuadrilla} autocomplete="off" data-testid="tardio-cuadrilla" />
      </div>
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="tardio-tarea">Tarea (texto libre)</label>
        <input id="tardio-tarea" type="text" class="campo" placeholder="Ej. Apoyo segundo carro" bind:value={tarea} autocomplete="off" data-testid="tardio-tarea" />
      </div>
    </div>

    <div>
      <div class="text-xs font-bold text-secundario mb-1.5">Compañeros de la cuadrilla nueva (nadie sale solo) · {companeros.length} elegidos:</div>
      <div class="border border-suave rounded-xl divide-y divide-suave" data-testid="companeros">
        <!-- El bombero que se enlaza ahora: siempre integrante; puede ser el líder. -->
        <div class="px-3 min-h-[52px] flex items-center justify-between gap-2 bg-superficie-alt" data-testid="fila-nuevo">
          <span class="flex items-center gap-2.5 min-w-0 pl-[30px]">
            <span class="text-sm font-bold text-primario truncate">{nombreBombero.trim() || 'Bombero que se enlaza'}</span>
            <span class="text-xs text-secundario shrink-0">({dispositivo_id} · se enlaza ahora)</span>
          </span>
          <button
            type="button"
            class="btn-base px-3 text-xs font-bold shrink-0 {lider === 'nuevo' ? 'btn-primario' : 'btn-secundario'}"
            onclick={() => (lider = 'nuevo')}
            aria-pressed={lider === 'nuevo'}
            data-testid="lider-nuevo"
          >
            {lider === 'nuevo' ? '★ Líder designado' : 'Hacer líder'}
          </button>
        </div>
        {#each lista as b (b.bombero_id)}
          {@const elegido = companeros.includes(b.bombero_id)}
          <div class="px-3 min-h-[52px] flex items-center justify-between gap-2 {elegido ? 'bg-superficie-alt' : 'bg-superficie'}" data-testid="fila-companero" data-bombero={b.bombero_id}>
            <label class="flex items-center gap-2.5 cursor-pointer flex-1 min-h-[52px] min-w-0">
              <input type="checkbox" class="w-5 h-5 shrink-0 accent-accion" checked={elegido} onchange={() => alternar(b.bombero_id)} />
              <StatusIcon estado={b.estado} />
              <span class="text-sm font-medium text-primario truncate">{b.nombre}</span>
              <span class="text-xs text-secundario shrink-0">
                ({b.cuadrilla_id === null ? 'disponible en PM' : `${nombreDe.get(b.cuadrilla_id) ?? '?'}${b.desplegado_desde ? ', desplegada' : ''}`})
              </span>
            </label>
            {#if elegido}
              <button
                type="button"
                class="btn-base px-3 text-xs font-bold shrink-0 {lider === b.bombero_id ? 'btn-primario' : 'btn-secundario'}"
                onclick={() => (lider = b.bombero_id)}
                aria-pressed={lider === b.bombero_id}
              >
                {lider === b.bombero_id ? '★ Líder designado' : 'Hacer líder'}
              </button>
            {/if}
          </div>
        {:else}
          <p class="p-3 text-sm text-secundario">No hay otros bomberos enlazados: nadie sale solo.</p>
        {/each}
      </div>
    </div>

    <AvisoMinimo integrantes={companeros.length + 1} minimo={nMin} />
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    <button type="button" class="btn-base btn-secundario" disabled={!puede} onclick={() => enlazar(false)} data-testid="tardio-armar">Enlazar y armar</button>
    <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={() => enlazar(true)} data-testid="tardio-desplegar">Enlazar y desplegar</button>
  {/snippet}
</Modal>
