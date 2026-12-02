<script lang="ts">
  // Tarjeta de una cuadrilla, en la columna del mapa (decisión del autor en P5): se abre al tocar su
  // encabezado de 32 px, que no admite botones de 44 px. Acciones:
  // * Desplegar / Replegar (D56): inicio y fin del tiempo desplegado; cada despliegue parte de cero
  //   (D58). Bajo N_mín_cuadrilla se despliega igual, con aviso (D80).
  // * Editar: integrantes, líder y tarea (SW-ASG-01 a 04).
  // * Subir / Bajar: el orden de la lista lo fija el CI (D57, A28).
  // * Disolver (D59 si está desplegada).
  import { operar, textoError } from '../acciones';
  import type { AvisoMinimo as TipoAviso, Cuadrilla } from '../api/tipos';
  import { duracion, horaServidor } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas } from '../vista';
  import AvisoMinimo from './AvisoMinimo.svelte';

  interface Props {
    clave: string;
    oncerrar: () => void;
  }
  let { clave, oncerrar }: Props = $props();

  const c = $derived(servidor.entidades[clave] as Cuadrilla | undefined);
  const orden = $derived(cuadrillas(servidor.entidades));
  const posicion = $derived(c ? orden.findIndex((x) => x.id === c.id) : -1);
  const lider = $derived(c?.lider_bombero_id == null ? null : (bomberos(servidor.entidades).find((b) => b.bombero_id === c.lider_bombero_id) ?? null));
  const nMin = $derived(servidor.parametros?.n_min_cuadrilla ?? 1);
  let enviando = $state(false);

  async function desplegarOReplegar(): Promise<void> {
    if (!c) return;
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

  async function mover(delta: -1 | 1): Promise<void> {
    if (!c || posicion < 0) return;
    const ids = orden.map((x) => x.id);
    const destino = posicion + delta;
    if (destino < 0 || destino >= ids.length) return;
    [ids[posicion], ids[destino]] = [ids[destino], ids[posicion]];
    enviando = true;
    try {
      await operar('PUT', '/api/cuadrillas/orden', { cuadrillas: ids });
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }
</script>

{#if c}
  <div class="absolute bottom-3 left-3 z-10 bg-superficie border-2 border-fuerte rounded-xl p-3 shadow-lg w-80 text-xs max-h-[calc(100%-1.5rem)] overflow-y-auto" data-testid="tarjeta-cuadrilla" data-cuadrilla={c.id}>
    <div class="flex items-center justify-between gap-2 mb-1">
      <span class="font-bold text-sm text-primario truncate">{c.tarea ? `${c.nombre} · ${c.tarea}` : c.nombre}</span>
      <button type="button" class="text-secundario hover:text-primario font-bold w-11 h-11 -mr-2 -my-2 cursor-pointer shrink-0" onclick={oncerrar} aria-label="Cerrar">✕</button>
    </div>
    <div class="text-secundario space-y-0.5 mb-2">
      <div>
        Líder: <strong class="text-primario">{lider?.nombre ?? 'sin líder'}</strong> · Integrantes: <strong class="text-primario">{c.miembros.length}</strong>
      </div>
      <div data-testid="estado-cuadrilla">
        {#if c.desplegada_desde}
          Desplegada desde las <strong class="text-primario">{horaServidor(c.desplegada_desde)}</strong> ·
          <strong class={c.alerta_t_zona ? 'text-alerta-texto' : 'text-primario'}>{duracion(segundosDesde(c.desplegada_desde))}</strong>
          {#if c.alerta_t_zona}<span class="ml-1 px-1.5 rounded text-[11px] font-bold bg-alerta text-sobre-alerta">Rotar</span>{/if}
        {:else}
          <strong class="text-primario">Replegada</strong> (en el PM)
        {/if}
      </div>
    </div>
    <div class="mb-2"><AvisoMinimo integrantes={c.miembros.length} minimo={nMin} /></div>
    <div class="grid grid-cols-2 gap-2">
      <button type="button" class="btn-base btn-primario col-span-2 text-sm" disabled={enviando} onclick={desplegarOReplegar} data-testid="desplegar-replegar">
        {c.desplegada_desde ? 'Replegar' : 'Desplegar'}
      </button>
      <button
        type="button"
        class="btn-base btn-secundario text-sm"
        onclick={() => abrirModal({ tipo: 'cuadrilla', destino: c.id, preseleccion: [] })}
        data-testid="editar-cuadrilla"
      >
        Editar
      </button>
      <button type="button" class="btn-base btn-secundario text-sm" onclick={() => abrirModal({ tipo: 'disolver', cuadrilla_id: c.id })} data-testid="disolver-cuadrilla">
        Disolver
      </button>
      <button type="button" class="btn-base btn-secundario text-sm" disabled={enviando || posicion <= 0} onclick={() => mover(-1)} data-testid="subir-cuadrilla">
        ↑ Subir
      </button>
      <button
        type="button"
        class="btn-base btn-secundario text-sm"
        disabled={enviando || posicion < 0 || posicion >= orden.length - 1}
        onclick={() => mover(1)}
        data-testid="bajar-cuadrilla"
      >
        ↓ Bajar
      </button>
    </div>
  </div>
{/if}
