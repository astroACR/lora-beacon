<script lang="ts">
  // "Identificar nodo" (D77, SW-ASG-06; protocolo de nodo no identificado, sección 4.3): el CI o el
  // ayudante registra el nodo como un equipo registrado cuyo node_id cambió (su asignación y su
  // cuadrilla siguen igual) o como un equipo nuevo (etiqueta impresa y tipo). La pista automática
  // propone el equipo, pero la decisión es de una persona. Queda en la bitácora con hora y perfil.
  import { operar, textoError } from '../acciones';
  import type { Nodo } from '../api/tipos';
  import { edad, textoPista, textoUtm } from '../formato';
  import { cerrarModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, nodos } from '../vista';
  import Modal from './Modal.svelte';

  interface Props {
    node_id: number;
  }
  let { node_id }: Props = $props();

  const TIPOS = [
    { id: 'wearable', texto: 'Wearable (bombero)' },
    { id: 'repetidor', texto: 'Repetidor' },
    { id: 'gateway', texto: 'Gateway' },
  ];

  const nodo = $derived(servidor.entidades[`no_identificado:${node_id}`] as Nodo | undefined);
  // svelte-ignore state_referenced_locally
  const texto = nodo?.node_id_texto ?? `!${node_id.toString(16).padStart(8, '0')}`;
  // Etiquetas conocidas para sugerir (las que la interfaz ve); el servidor decide si existe.
  const conocidas = $derived(
    [
      ...new Set([
        ...(nodo?.pistas.map((p) => p.dispositivo_id) ?? []),
        ...bomberos(servidor.entidades).map((b) => b.dispositivo_id),
        ...nodos(servidor.entidades, 'sin_enlazar').map((n) => n.dispositivo_id ?? ''),
        ...nodos(servidor.entidades, 'infra').map((n) => n.dispositivo_id ?? ''),
      ]),
    ].filter(Boolean),
  );

  // svelte-ignore state_referenced_locally
  let caso = $state<'registrado' | 'nuevo'>(nodo?.pistas.length ? 'registrado' : 'nuevo');
  // svelte-ignore state_referenced_locally
  let etiqueta = $state(nodo?.pistas[0]?.dispositivo_id ?? '');
  let tipo = $state('wearable');
  let error = $state<string | null>(null);
  let enviando = $state(false);
  const codigo = $derived(etiqueta.trim().toUpperCase());
  const puede = $derived(codigo !== '' && !enviando);

  // Si otro operador lo identifica mientras tanto, el nodo deja de ser no identificado.
  $effect(() => {
    if (!nodo && !enviando) {
      avisar(`${texto} ya no es un nodo no identificado.`, 'info');
      cerrarModal();
    }
  });

  async function identificar(): Promise<void> {
    if (!puede) return;
    enviando = true;
    error = null;
    try {
      await operar('POST', `/api/nodos/${encodeURIComponent(texto)}/identificar`, {
        dispositivo_id: codigo,
        tipo: caso === 'nuevo' ? tipo : null,
      });
      if (caso === 'nuevo' && tipo === 'wearable')
        avisar(`${texto} quedó registrado como ${codigo}. Aparece "sin enlazar": enlázalo y arma su cuadrilla antes de desplegar (SW-ASG-05).`, 'ok');
      else avisar(`${texto} quedó identificado como ${codigo}.`, 'ok');
      cerrarModal();
      return;
    } catch (e) {
      error = textoError(e);
    }
    enviando = false;
  }
</script>

<Modal titulo="Identificar nodo {texto}" oncerrar={cerrarModal} testid="modal-identificar" ancho="lg">
  {#if nodo}
    <div class="text-xs text-secundario mb-3 space-y-0.5">
      <div>
        Primer paquete: <strong class="text-primario">hace {edad(segundosDesde(nodo.primer_contacto))}</strong> · Último:
        <strong class="text-primario">hace {edad(segundosDesde(nodo.ultimo_contacto))}</strong>
        · Posición: <strong class="text-primario">{nodo.posicion ? textoUtm(nodo.posicion.utm) : 'sin posición'}</strong>
      </div>
      {#each nodo.pistas as p (p.dispositivo_id)}
        <div class="font-semibold text-primario" data-testid="pista">Pista: {textoPista(p, texto)}.</div>
      {:else}
        <div>Sin pista automática: ningún equipo registrado dejó de reportar justo antes.</div>
      {/each}
    </div>
  {/if}

  <fieldset class="space-y-2">
    <legend class="text-xs font-bold uppercase tracking-wider text-secundario mb-2">¿Qué equipo es?</legend>
    <label class="flex items-center gap-3 p-3 min-h-[48px] rounded-xl border cursor-pointer {caso === 'registrado' ? 'border-fuerte bg-superficie-alt' : 'border-suave'}">
      <input type="radio" name="caso-identificar" value="registrado" bind:group={caso} class="w-5 h-5 accent-accion" data-testid="caso-registrado" />
      <span class="text-sm font-semibold text-primario">Un equipo registrado que cambió su node_id</span>
    </label>
    <label class="flex items-center gap-3 p-3 min-h-[48px] rounded-xl border cursor-pointer {caso === 'nuevo' ? 'border-fuerte bg-superficie-alt' : 'border-suave'}">
      <input type="radio" name="caso-identificar" value="nuevo" bind:group={caso} class="w-5 h-5 accent-accion" data-testid="caso-nuevo" />
      <span class="text-sm font-semibold text-primario">Un equipo nuevo (dar de alta con su etiqueta impresa)</span>
    </label>
  </fieldset>

  <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-3">
    <div class={caso === 'nuevo' ? '' : 'sm:col-span-2'}>
      <label class="block text-xs font-bold text-secundario mb-1" for="id-etiqueta">Etiqueta impresa en la carcasa</label>
      <input id="id-etiqueta" type="text" class="campo font-mono" placeholder="Ej. LB-06" list="etiquetas-conocidas" bind:value={etiqueta} autocomplete="off" data-testid="id-etiqueta" />
      <datalist id="etiquetas-conocidas">
        {#each conocidas as c (c)}<option value={c}></option>{/each}
      </datalist>
    </div>
    {#if caso === 'nuevo'}
      <div>
        <label class="block text-xs font-bold text-secundario mb-1" for="id-tipo">Tipo</label>
        <select id="id-tipo" class="campo" bind:value={tipo} data-testid="id-tipo">
          {#each TIPOS as t (t.id)}<option value={t.id}>{t.texto}</option>{/each}
        </select>
      </div>
    {/if}
  </div>

  {#if error}
    <div class="mt-3 p-3 rounded-lg text-sm font-semibold bg-alerta-fondo text-alerta-texto border border-alerta" role="alert" data-testid="identificar-error">{error}</div>
  {/if}

  {#snippet pie()}
    <button type="button" class="btn-base btn-secundario" onclick={cerrarModal}>Cancelar</button>
    <button type="button" class="btn-base btn-primario" disabled={!puede} onclick={identificar} data-testid="identificar-confirmar">Identificar nodo</button>
  {/snippet}
</Modal>
