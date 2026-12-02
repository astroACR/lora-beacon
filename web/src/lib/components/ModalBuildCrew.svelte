<script lang="ts">
  // Armar o editar una cuadrilla (SW-ASG-01 a 04). Se abre desde "Armar cuadrilla" en la columna
  // del mapa, desde la tarjeta de inspección de un bombero (mapa o lista, A10) o desde la tarjeta
  // de una cuadrilla ("Editar"). La selección se hace aquí, con filas de al menos 48 px usables con
  // guantes: la lista de personal no lleva casillas (D78).
  // * Destino: una cuadrilla nueva (queda al final de la lista, D57) o una existente.
  // * Pasar a un bombero de otra cuadrilla cierra su pertenencia anterior y conserva el historial
  //   (SW-ASG-03); lo hace el servidor.
  // * Bajo N_mín_cuadrilla, aviso sin bloqueo (D80).
  import { operar, textoError } from '../acciones';
  import type { AvisoMinimo as TipoAviso, Bombero, Cuadrilla } from '../api/tipos';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas } from '../vista';
  import AvisoMinimo from './AvisoMinimo.svelte';
  import Modal from './Modal.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    destino: number | 'nueva';
    preseleccion: number[];
  }
  let { destino: destinoInicial, preseleccion }: Props = $props();

  const lista = $derived(bomberos(servidor.entidades));
  const todas = $derived(cuadrillas(servidor.entidades));
  const nombreDe = $derived(new Map(todas.map((c) => [c.id, c.nombre])));
  const nMin = $derived(servidor.parametros?.n_min_cuadrilla ?? 1);

  // svelte-ignore state_referenced_locally
  let destino = $state<number | 'nueva'>(destinoInicial);
  let nombre = $state('');
  let tarea = $state('');
  let miembros = $state<number[]>([]);
  let lider = $state<number | null>(null);
  let enviando = $state(false);
  // Lo que tenía la cuadrilla existente al elegirla, para mandar solo los cambios (PATCH).
  let original: { miembros: number[]; lider: number | null; tarea: string } | null = null;

  function sugerirNombre(): string {
    const usados = new Set(todas.map((c) => c.nombre));
    let n = todas.length + 1;
    while (usados.has(`C${n}`)) n++;
    return `C${n}`;
  }

  function elegirDestino(d: number | 'nueva'): void {
    destino = d;
    if (d === 'nueva') {
      original = null;
      nombre = sugerirNombre();
      tarea = '';
      miembros = [...preseleccion];
      lider = preseleccion[0] ?? null;
      return;
    }
    const c = todas.find((x) => x.id === d);
    if (!c) return;
    original = { miembros: [...c.miembros], lider: c.lider_bombero_id, tarea: c.tarea ?? '' };
    nombre = c.nombre;
    tarea = c.tarea ?? '';
    miembros = [...c.miembros, ...preseleccion.filter((b) => !c.miembros.includes(b))];
    lider = c.lider_bombero_id ?? miembros[0] ?? null;
  }
  // svelte-ignore state_referenced_locally
  elegirDestino(destinoInicial);

  const cuadrillaDestino = $derived<Cuadrilla | null>(destino === 'nueva' ? null : (todas.find((c) => c.id === destino) ?? null));
  const puede = $derived(!enviando && (destino === 'nueva' ? nombre.trim() !== '' && miembros.length > 0 : cuadrillaDestino !== null));

  function alternar(id: number): void {
    if (miembros.includes(id)) {
      miembros = miembros.filter((b) => b !== id);
      if (lider === id) lider = miembros[0] ?? null;
    } else {
      miembros = [...miembros, id];
      if (lider === null) lider = id;
    }
  }

  function origen(b: Bombero): string {
    if (b.cuadrilla_id === null) return 'PM';
    const n = nombreDe.get(b.cuadrilla_id) ?? '?';
    return b.desplegado_desde ? `${n}, desplegada` : n;
  }

  async function guardar(): Promise<void> {
    if (!puede) return;
    enviando = true;
    try {
      if (destino === 'nueva') {
        const r = await operar<{ aviso_minimo: TipoAviso | null }>('POST', '/api/cuadrillas', {
          nombre: nombre.trim(),
          tarea: tarea.trim() || null,
          miembros,
          lider_bombero_id: lider,
        });
        avisar(`Cuadrilla "${nombre.trim()}" asignada.`, r.aviso_minimo ? 'warn' : 'ok');
      } else if (original) {
        const cuerpo: Record<string, unknown> = {
          agregar: miembros.filter((b) => !original!.miembros.includes(b)),
          retirar: original.miembros.filter((b) => !miembros.includes(b)),
        };
        if (lider !== original.lider) cuerpo.lider_bombero_id = lider;
        if (tarea.trim() !== original.tarea) cuerpo.tarea = tarea.trim();
        await operar('PATCH', `/api/cuadrillas/${destino}`, cuerpo);
        avisar(`Cuadrilla "${nombre}" actualizada.`, 'ok');
      }
      cerrarModal();
    } catch (e) {
      avisar(textoError(e), 'danger');
      enviando = false;
    }
  }
</script>

<Modal titulo={destino === 'nueva' ? 'Armar Cuadrilla y Asignar Tarea' : `Editar Cuadrilla ${nombre}`} oncerrar={cerrarModal} testid="modal-cuadrilla" ancho="xl">
  <div class="space-y-4">
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="cu-destino">Cuadrilla</label>
        <select
          id="cu-destino"
          class="campo"
          value={String(destino)}
          onchange={(e) => elegirDestino(e.currentTarget.value === 'nueva' ? 'nueva' : Number(e.currentTarget.value))}
          data-testid="destino-cuadrilla"
        >
          <option value="nueva">Cuadrilla nueva</option>
          {#each todas as c (c.id)}<option value={String(c.id)}>{c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre}</option>{/each}
        </select>
      </div>
      {#if destino === 'nueva'}
        <div>
          <label class="block text-xs font-bold text-secundario mb-1" for="cu-nombre">Identificador de cuadrilla</label>
          <input id="cu-nombre" type="text" class="campo" placeholder="Ej. C5" bind:value={nombre} autocomplete="off" data-testid="nombre-cuadrilla" />
        </div>
      {/if}
      <div class="sm:col-span-2">
        <label class="block text-xs font-bold text-secundario mb-1" for="cu-tarea">Tarea táctica (texto libre - D13)</label>
        <input id="cu-tarea" type="text" class="campo" placeholder="Ej. Liquidación perímetro norte" bind:value={tarea} autocomplete="off" data-testid="tarea-cuadrilla" />
      </div>
    </div>

    <div>
      <div class="text-xs font-bold text-secundario mb-1.5">Integrantes seleccionados ({miembros.length}) y designación de Líder:</div>
      <div class="border border-suave rounded-xl divide-y divide-suave" data-testid="integrantes">
        {#each lista as b (b.bombero_id)}
          {@const elegido = miembros.includes(b.bombero_id)}
          <div class="px-3 min-h-[52px] flex items-center justify-between gap-2 {elegido ? 'bg-superficie-alt' : 'bg-superficie'}" data-testid="fila-integrante" data-bombero={b.bombero_id}>
            <label class="flex items-center gap-2.5 cursor-pointer flex-1 min-h-[52px] min-w-0">
              <input type="checkbox" class="w-5 h-5 shrink-0 accent-accion" checked={elegido} onchange={() => alternar(b.bombero_id)} />
              <StatusIcon estado={b.estado} />
              <span class="text-sm font-medium text-primario truncate">{b.nombre}</span>
              <span class="text-xs text-secundario shrink-0">({b.dispositivo_id} · {origen(b)})</span>
            </label>
            {#if elegido}
              <button
                type="button"
                class="btn-base px-3 text-xs font-bold shrink-0 {lider === b.bombero_id ? 'btn-primario' : 'btn-secundario'}"
                onclick={() => (lider = b.bombero_id)}
                aria-pressed={lider === b.bombero_id}
                data-testid="lider-{b.bombero_id}"
              >
                {lider === b.bombero_id ? '★ Líder designado' : 'Hacer líder'}
              </button>
            {/if}
          </div>
        {:else}
          <p class="p-3 text-sm text-secundario">Sin bomberos enlazados en el incidente.</p>
        {/each}
      </div>
    </div>

    <AvisoMinimo integrantes={miembros.length} minimo={nMin} />
  </div>

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={guardar} data-testid="guardar-cuadrilla">Guardar cuadrilla</button>
  {/snippet}
</Modal>
