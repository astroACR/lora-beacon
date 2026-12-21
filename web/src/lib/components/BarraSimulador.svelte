<script lang="ts">
  // Barra del simulador (A18): solo existe con --demo y lleva la etiqueta "DATOS SIMULADOS". Cada
  // botón le pide al simulador del servidor que "transmita" algo; el paquete entra a la misma cola que
  // la ingesta real y pasa por el motor de verdad. No son acciones de un operador: no llevan perfil
  // ni van a la bitácora (quedan en la tabla evento como cualquier paquete).
  import { cabecerasToken, url } from '../api/cliente';
  import { servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, nodos, salud } from '../vista';

  interface Props {
    enfocado: string | null;
  }
  let { enfocado }: Props = $props();

  const equipos = $derived([
    ...bomberos(servidor.entidades)
      .filter((b) => b.dispositivo_id !== null)
      .map((b) => ({ id: b.dispositivo_id!, texto: `${b.dispositivo_id} · ${b.nombre}` })),
    ...nodos(servidor.entidades, 'sin_enlazar').map((n) => ({ id: n.dispositivo_id!, texto: `${n.dispositivo_id} · sin enlazar` })),
  ]);
  let elegido = $state('');
  // El equipo de la tarjeta abierta, si es un bombero; si no, el primero de la lista.
  $effect(() => {
    const e = enfocado ? servidor.entidades[enfocado] : undefined;
    if (e?.tipo === 'bombero' && e.dispositivo_id) elegido = e.dispositivo_id;
    else if (!equipos.some((x) => x.id === elegido)) elegido = equipos[0]?.id ?? '';
  });
  const conectado = $derived(salud(servidor.entidades)?.conectado ?? false);
  const uTerm = $derived(servidor.parametros?.u_term_c ?? 0);

  async function sim(ruta: string, texto: string): Promise<void> {
    try {
      const r = await fetch(url(`/api/demo/${ruta}`), { method: 'POST', headers: cabecerasToken() });
      if (!r.ok) {
        const d = (await r.json().catch(() => null))?.detail;
        avisar(`Simulador: ${d?.mensaje ?? `error ${r.status}`}`, 'warn');
        return;
      }
      avisar(`Simulador: ${texto}.`, 'info');
    } catch {
      avisar('No se pudo contactar al servidor local.', 'danger');
    }
  }

  const BOTON = 'shrink-0 h-9 px-2.5 rounded-lg font-semibold cursor-pointer border border-suave hover:bg-superficie-alt text-primario disabled:opacity-40';
</script>

<!-- Una sola fila (se desplaza en horizontal): es una herramienta de demo y no debe quitarle alto al mapa. -->
<div
  class="px-3 py-2 rounded-xl bg-superficie border border-dashed border-suave flex items-center gap-2 text-xs whitespace-nowrap overflow-x-auto shrink-0"
  data-testid="barra-simulador"
>
  <span class="font-bold text-primario uppercase tracking-wider shrink-0">Datos simulados · simulador:</span>
  <select class="h-9 px-2 rounded-lg border border-suave bg-superficie-alt text-primario font-semibold" bind:value={elegido} aria-label="Equipo del simulador" data-testid="sim-equipo">
    {#each equipos as e (e.id)}<option value={e.id}>{e.texto}</option>{/each}
  </select>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`mayday/${elegido}`, `mayday de ${elegido}`)} data-testid="sim-mayday">+ Activar Mayday</button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`cancelar/${elegido}`, `${elegido} cancela su mayday`)} data-testid="sim-cancelar">
    Bombero cancela (5 s)
  </button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`inmovil/${elegido}`, `${elegido} inmóvil`)}>Inmóvil (150 s)</button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`mover/${elegido}`, `${elegido} se mueve`)}>Se mueve</button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`termica/${elegido}`, `${elegido} sobre ${uTerm} °C`)}>Térmica (&gt;{uTerm}°C)</button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`enfriar/${elegido}`, `${elegido} se enfría`)}>Se enfría</button>
  <button type="button" class={BOTON} disabled={!elegido} onclick={() => sim(`reiniciar/${elegido}`, `${elegido} se reinició (contador 0)`)} data-testid="sim-reiniciar">
    ↻ Reiniciar nodo
  </button>
  <button type="button" class={BOTON} onclick={() => sim('nodo-tardio', 'llega un nodo sin enlazar')} data-testid="sim-nodo-tardio">+ Llega nodo "Sin enlazar"</button>
  <button type="button" class={BOTON} onclick={() => sim('no-identificado', 'reporta un nodo no identificado')} data-testid="sim-no-identificado">+ Nodo no identificado</button>
  <button type="button" class={BOTON} onclick={() => sim('no-identificado/mayday', 'mayday de un nodo no identificado')}>Mayday no identificado</button>
  <button
    type="button"
    class={BOTON}
    onclick={() => (conectado ? sim('gateway/cortar', 'se desconecta el USB del gateway') : sim('gateway/reconectar', 'se reconecta el gateway'))}
    data-testid="sim-gateway"
  >
    {conectado ? 'Desconectar USB GW' : 'Reconectar USB GW'}
  </button>
</div>
