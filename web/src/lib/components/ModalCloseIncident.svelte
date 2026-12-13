<script lang="ts">
  // Cierre de incidente (D49, D59, A27).
  // * Rechazado si quedan maydays sin cerrar (D49).
  // * Si hay cuadrillas desplegadas, muestra el aviso de D59 (hora, integrantes, tarea y zona) y
  //   cierra solo tras la confirmación del operador.
  // * Al cerrar, pasa a la pantalla Closed.svelte con las 4 exportaciones CSV y la reproducción.
  import { ErrorApi, operar, textoError } from '../acciones';
  import type { Utm } from '../api/tipos';
  import { horaServidor, textoUtm } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { servidor } from '../stores/servidor.svelte';
  import { irACerrado } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { alarmasOrdenadas, bomberos, incidente } from '../vista';
  import Modal from './Modal.svelte';

  interface AvisoCuadrilla {
    id: number;
    nombre: string;
    tarea: string | null;
    desplegada_desde: string;
    integrantes: { bombero_id: number; nombre: string; dispositivo_id: string }[];
    zona_aproximada: { utm: Utm; posiciones: number } | null;
  }

  const inc = $derived(incidente(servidor.entidades));
  const hayMaydays = $derived(alarmasOrdenadas(servidor.entidades).length > 0);
  const sinCaracterizar = $derived(bomberos(servidor.entidades).filter((b) => !b.caracterizado));
  let desplegadas = $state<AvisoCuadrilla[] | null>(null);
  let enviando = $state(false);
  let valoresServicio = $state<Record<string, string>>({});
  let guardandoNodo = $state<string | null>(null);

  async function caracterizarRapido(dispositivoId: string): Promise<void> {
    const txt = (valoresServicio[dispositivoId] ?? '').trim();
    if (!txt) return;
    guardandoNodo = dispositivoId;
    try {
      const cuerpo = /^\d+$/.test(txt) ? { numero_servicio: Number(txt) } : { nombre: txt };
      await operar('POST', `/api/nodos/${encodeURIComponent(dispositivoId)}/caracterizar`, cuerpo);
      avisar(`Nodo ${dispositivoId} caracterizado.`, 'ok');
      valoresServicio[dispositivoId] = '';
    } catch (e) {
      avisar(textoError(e), 'danger');
    } finally {
      guardandoNodo = null;
    }
  }

  async function cerrar(replegar: number[]): Promise<void> {
    if (!inc || enviando || hayMaydays) return;
    const incidenteId = inc.id;
    enviando = true;
    try {
      await operar('POST', `/api/incidentes/${incidenteId}/cerrar`, { replegar });
      avisar('Incidente cerrado. Exportación SCI y reproducción listas.', 'ok');
      cerrarModal();
      irACerrado(incidenteId);
    } catch (e) {
      if (e instanceof ErrorApi && e.codigo === 'cuadrillas_desplegadas') {
        desplegadas = (e.detalle.cuadrillas as AvisoCuadrilla[]) ?? [];
      } else {
        avisar(textoError(e), 'danger');
      }
      enviando = false;
    }
  }
</script>

{#if inc}
  <Modal titulo="¿Cerrar incidente operativo?" oncerrar={cerrarModal} testid="modal-cerrar-incidente">
    {#if hayMaydays}
      <div class="p-3 rounded-xl bg-mayday-fondo border-2 border-mayday text-mayday-texto text-sm font-semibold" data-testid="bloqueo-mayday-modal">
        No se puede cerrar el incidente mientras haya maydays sin cerrar. Ciérralos primero con «Emergencia superada».
      </div>
    {:else if desplegadas}
      <div class="space-y-3">
        <div class="p-3 rounded-xl bg-alerta-fondo border border-alerta text-alerta-texto text-xs font-semibold" data-testid="aviso-cuadrillas-desplegadas">
          Hay {desplegadas.length === 1 ? 'una cuadrilla desplegada' : `${desplegadas.length} cuadrillas desplegadas`}. Si confirmas el cierre,
          se registrarán replegadas a esta hora en la bitácora y en el registro de despliegues.
        </div>
        <div class="space-y-2 max-h-60 overflow-y-auto">
          {#each desplegadas as c (c.id)}
            <div class="p-3 rounded-xl bg-superficie-alt border border-suave text-xs space-y-1">
              <div class="font-bold text-primario">{c.nombre}{c.tarea ? ` · ${c.tarea}` : ''}</div>
              <div class="text-secundario">Desplegada desde las <strong class="text-primario">{horaServidor(c.desplegada_desde)}</strong></div>
              <div class="text-secundario">
                Integrantes ({c.integrantes.length}): <strong class="text-primario">{c.integrantes.map((i) => i.nombre).join(', ')}</strong>
              </div>
              <div class="text-secundario">
                Zona aproximada: <strong class="text-primario">{c.zona_aproximada ? textoUtm(c.zona_aproximada.utm) : 'sin posiciones'}</strong>
              </div>
            </div>
          {/each}
        </div>
      </div>
    {:else}
      <div class="space-y-3">
        <p class="text-sm text-secundario">
          Se cerrará la contabilidad en vivo de <strong class="text-primario">{inc.nombre || 'este incidente sin nombre asignado'}</strong> y se habilitará la descarga de
          <strong class="text-primario">SCI 211</strong>, <strong class="text-primario">SCI 204</strong>, <strong class="text-primario">registro completo</strong>
          y <strong class="text-primario">despliegues</strong> en CSV, además de la reproducción histórica del incidente.
        </p>

        {#if sinCaracterizar.length > 0}
          <div class="p-3 rounded-xl bg-alerta-fondo border border-alerta text-alerta-texto text-xs space-y-2" data-testid="aviso-sin-caracterizar-cierre">
            <div class="font-bold">
              ⚠ Quedan {sinCaracterizar.length} {sinCaracterizar.length === 1 ? 'nodo sin caracterizar' : 'nodos sin caracterizar'}.
              Puedes ingresar su Nº de servicio ahora o cerrar igualmente (se exportarán como «Sin caracterizar» conservando todos sus tiempos y posiciones).
            </div>
            <div class="space-y-1.5 max-h-40 overflow-y-auto">
              {#each sinCaracterizar as b (b.bombero_id)}
                {#if b.dispositivo_id}
                  {@const dispId = b.dispositivo_id}
                  <form
                    class="flex items-center gap-1.5 bg-superficie/90 text-primario p-1.5 rounded-lg border border-suave"
                    onsubmit={(ev) => {
                      ev.preventDefault();
                      void caracterizarRapido(dispId);
                    }}
                  >
                    <span class="font-mono font-bold text-xs shrink-0">Nodo {dispId}</span>
                    {#if b.compania_nombre_corto}
                      <span class="text-[11px] text-secundario shrink-0">({b.compania_nombre_corto})</span>
                    {/if}
                    <input
                      type="text"
                      class="campo py-0.5 text-xs flex-1 min-w-0"
                      placeholder="Nº servicio o nombre…"
                      value={valoresServicio[dispId] ?? ''}
                      oninput={(ev) => (valoresServicio[dispId] = (ev.target as HTMLInputElement).value)}
                    />
                    <button
                      type="submit"
                      class="px-2 py-1 rounded bg-accion text-sobre-accion font-bold text-[11px] cursor-pointer disabled:opacity-50"
                      disabled={guardandoNodo === dispId || !(valoresServicio[dispId] ?? '').trim()}
                    >
                      OK
                    </button>
                  </form>
                {/if}
              {/each}
            </div>
          </div>
        {/if}
      </div>
    {/if}

    {#snippet pie()}
      <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Volver a operación</button>
      {#if !hayMaydays}
        {#if desplegadas}
          <button
            type="button"
            class="btn-base btn-primario"
            disabled={enviando}
            onclick={() => cerrar(desplegadas!.map((c) => c.id))}
            data-testid="confirmar-cierre-desplegadas"
          >
            {enviando ? 'Cerrando…' : 'Confirmar repliegue y cerrar incidente'}
          </button>
        {:else}
          <button
            type="button"
            class="btn-base btn-primario"
            disabled={enviando}
            onclick={() => cerrar([])}
            data-testid="confirmar-cerrar-incidente"
          >
            {enviando ? 'Cerrando…' : 'Cerrar incidente'}
          </button>
        {/if}
      {/if}
    {/snippet}
  </Modal>
{/if}
