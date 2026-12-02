<script lang="ts">
  // Columna derecha de 480 px: lista de personal agrupada por cuadrilla (SW-UI-06), sin
  // desplazamiento con N_bomberos (SIS-UI-01). Sin casillas ni barras de acción y sin avisos: los de
  // equipos sin enlazar y nodos no identificados van en la columna del mapa (D78). Tocar una fila
  // abre la tarjeta del bombero; tocar un encabezado, la de su cuadrilla.
  import { servidor } from '../stores/servidor.svelte';
  import { grupos } from '../vista';
  import CrewHeader from './CrewHeader.svelte';
  import FirefighterRow from './FirefighterRow.svelte';

  interface Props {
    enfocado: string | null;
    onenfocar: (clave: string) => void;
    antiguos: boolean;
  }
  let { enfocado, onenfocar, antiguos }: Props = $props();

  const lista = $derived(grupos(servidor.entidades));
</script>

<aside class="relative w-full lg:w-[480px] shrink-0 bg-superficie border-l border-suave flex flex-col overflow-hidden">
  <div class="overflow-y-auto flex-1" data-testid="lista-personal">
    {#each lista as g (g.cuadrilla?.id ?? 'pm')}
      <div class="mb-0.5" data-testid="grupo-cuadrilla">
        <CrewHeader
          cuadrilla={g.cuadrilla}
          enfocado={g.cuadrilla !== null && enfocado === `cuadrilla:${g.cuadrilla.id}`}
          onenfocar={g.cuadrilla ? () => onenfocar(`cuadrilla:${g.cuadrilla!.id}`) : undefined}
        />
        {#each g.filas as b (b.bombero_id)}
          <FirefighterRow bombero={b} enfocado={enfocado === `bombero:${b.bombero_id}`} onenfocar={() => onenfocar(`bombero:${b.bombero_id}`)} />
        {/each}
      </div>
    {:else}
      <p class="p-4 text-sm text-secundario">Sin bomberos enlazados en el incidente.</p>
    {/each}
  </div>

  {#if antiguos}
    <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
  {/if}
</aside>
