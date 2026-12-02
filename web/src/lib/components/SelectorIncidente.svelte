<script lang="ts">
  // Selectores de T_rastro y T_zona sobre el mapa (maqueta: "Rastro" y "Rotación"). Los cambia
  // cualquier perfil durante el incidente y quedan en la bitácora con hora y perfil (PATCH). El
  // servidor recalcula la alerta de T_zona (D56); los rastros se dibujan en P6, así que T_rastro aún
  // no cambia lo que se ve.
  import { operar, textoError } from '../acciones';
  import { horasMin } from '../formato';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { incidente } from '../vista';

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
  <div class="bg-superficie/95 px-2.5 py-1 rounded-lg border border-suave shadow-sm flex items-center gap-2 text-xs" data-testid="selector-incidente">
    <span class="font-semibold text-secundario" title="Recorrido visible (T_rastro); los rastros se dibujan en P6">Rastro:</span>
    {#each rastros as r (r)}
      <button
        type="button"
        class="h-9 px-2 rounded font-semibold cursor-pointer {inc.t_rastro === r ? 'btn-primario' : 'text-secundario hover:text-primario'}"
        disabled={enviando}
        aria-pressed={inc.t_rastro === r}
        onclick={() => inc.t_rastro !== r && cambiar({ t_rastro: r }, `Rastro visible: ${textoRastro(r)}`)}
        data-testid="rastro-{r}"
      >
        {textoRastro(r)}
      </button>
    {/each}
    <span class="text-suave mx-0.5" aria-hidden="true">|</span>
    <label class="font-semibold text-secundario" for="sel-tzona" title="Alerta de tiempo en zona (T_zona)">Rotación:</label>
    <select
      id="sel-tzona"
      class="h-9 bg-superficie-alt text-primario font-semibold rounded px-1.5 border border-suave cursor-pointer"
      value={String(inc.t_zona_min)}
      disabled={enviando}
      onchange={(e) => {
        const m = Number(e.currentTarget.value);
        void cambiar({ t_zona_min: m }, `Alerta de rotación (T_zona): ${horasMin(m)}`);
      }}
      data-testid="sel-tzona"
    >
      {#each zonas as m (m)}<option value={String(m)}>{horasMin(m)}</option>{/each}
    </select>
  </div>
{/if}
