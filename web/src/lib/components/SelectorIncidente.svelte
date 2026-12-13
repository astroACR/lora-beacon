<script lang="ts">
  // Selectores de T_rastro y T_zona (maqueta: "Rastro" y "Rotación"). Los cambia cualquier perfil
  // durante el incidente y quedan en la bitácora con hora y perfil (PATCH).
  import { operar, textoError } from '../acciones';
  import { horasMin } from '../formato';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { incidente } from '../vista';

  interface Props {
    mostrarRastro?: boolean;
    mostrarRotacion?: boolean;
  }
  let { mostrarRastro = true, mostrarRotacion = true }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const rastros = $derived(servidor.parametros?.t_rastro_opciones ?? []);
  const zonas = $derived.by(() => {
    const o = [...(servidor.parametros?.t_zona_opciones_min ?? [])];
    if (inc && !o.includes(inc.t_zona_min)) o.push(inc.t_zona_min);
    return o.sort((a, b) => a - b);
  });
  let enviando = $state(false);

  function textoRastro(r: string): string {
    return r === 'todo' ? 'Todo' : r.replace('m', ' min').replace('h', ' h');
  }

  async function cambiar(cuerpo: { t_rastro?: string; t_zona_min?: number }, texto: string): Promise<void> {
    if (!inc) return;
    enviando = true;
    try {
      await operar('PATCH', `/api/incidentes/${inc.id}`, cuerpo);
      avisar(`${texto}. Queda en la bitácora.`, 'ok');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    enviando = false;
  }
</script>

{#if inc}
  <div class="ctrl-mapa flex items-center gap-1.5 px-2.5 py-1 text-xs" data-testid={mostrarRastro ? 'selector-rastro' : 'selector-rotacion'}>
    {#if mostrarRastro}
      <span class="font-semibold text-secundario" title="Recorrido visible en el mapa">Rastro:</span>
      {#each rastros as r (r)}
        <button
          type="button"
          class="h-7 rounded-md px-2 font-semibold cursor-pointer {inc.t_rastro === r ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
          disabled={enviando}
          aria-pressed={inc.t_rastro === r}
          onclick={() => inc.t_rastro !== r && cambiar({ t_rastro: r }, `Rastro visible: ${textoRastro(r)}`)}
          data-testid="rastro-{r}"
        >
          {textoRastro(r)}
        </button>
      {/each}
    {/if}
    {#if mostrarRastro && mostrarRotacion}<span class="mx-0.5 text-suave" aria-hidden="true">|</span>{/if}
    {#if mostrarRotacion}
      <label class="font-semibold text-secundario" for="sel-tzona" title="Alerta de tiempo en zona">Rotación:</label>
      <select
        id="sel-tzona"
        class="h-7 rounded-md border border-suave bg-superficie-alt px-1.5 font-semibold text-secundario hover:text-primario cursor-pointer"
        value={String(inc.t_zona_min)}
        disabled={enviando}
        onchange={(e) => {
          const m = Number(e.currentTarget.value);
          void cambiar({ t_zona_min: m }, `Alerta de rotación: ${horasMin(m)}`);
        }}
        data-testid="sel-tzona"
      >
        {#each zonas as m (m)}<option value={String(m)}>{horasMin(m)}</option>{/each}
      </select>
    {/if}
  </div>
{/if}
