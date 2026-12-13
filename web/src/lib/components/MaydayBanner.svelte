<script lang="ts">
  // Alarma de mayday (U2, D31): activa (parpadea, borde grueso), reconocida y cancelada por el
  // bombero (borde punteado). Muestra nombre, cuadrilla y última posición en UTM (SIS-CON-02,
  // SIS-UBI-07), con distancia y rumbo desde el PM y los compañeros más cercanos.
  // A7: "Reconocer" es la acción principal y "Cerrar mayday" la secundaria; un reconocido o cancelado
  // solo ofrece "Cerrar mayday" (SIS-CON-11). Reconocer registra hora y perfil (SIS-CON-09) y no
  // cierra: el cierre pide "Confirmado por" en su modal (D31). Sin perfil elegido (pantalla de perfil,
  // D48) las acciones esperan a que se elija uno.
  import { operar, textoError } from '../acciones';
  import type { Alarma, Bombero, Cuadrilla, Utm } from '../api/tipos';
  import { distancia, distanciaRumbo, edad, etiquetaPerfil, horaServidor, textoUtm } from '../formato';
  import { abrirModal } from '../stores/modal.svelte';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import { bomberos, cuadrillas, gateway, pmActual, tituloAlarma } from '../vista';

  interface Props {
    alarma: Alarma;
    oncentrar?: (alarma: Alarma) => void;
    compacto?: boolean;
  }
  let { alarma: a, oncentrar, compacto = false }: Props = $props();

  // Compañeros más cercanos que se muestran (maqueta).
  const CERCANOS = 2;

  const lista = $derived(bomberos(servidor.entidades));
  const listaCuadrillas = $derived(cuadrillas(servidor.entidades));
  const pm = $derived<Utm | null>(pmActual(servidor.entidades)?.posicion?.utm ?? gateway(servidor.entidades)?.posicion?.utm ?? null);

  const titulo = $derived(tituloAlarma(a, lista, listaCuadrillas));

  const lineaPosicion = $derived.by(() => {
    const p = a.posicion;
    if (p === null) return 'Sin posición conocida';
    const partes = [textoUtm(p.utm)];
    if (pm) {
      const { metros, rumbo } = distanciaRumbo(pm, p.utm);
      partes.push(`${metros} m al ${rumbo} del PM`);
    }
    // D67: la antigüedad de la posición del mayday puede ser desconocida.
    const s = segundosDesde(p.ts);
    partes.push(s === null ? 'antigüedad de la posición desconocida' : `posición hace ${edad(s)}`);
    return partes.join(' · ');
  });

  const cercanos = $derived.by(() => {
    const p = a.posicion;
    if (p === null) return null;
    return lista
      .filter((b) => b.bombero_id !== a.bombero_id && b.cuadrilla_id !== null && b.posicion !== null)
      .map((b) => ({ nombre: b.nombre, metros: Math.round(distancia(p.utm, b.posicion!.utm)) }))
      .sort((x, y) => x.metros - y.metros)
      .slice(0, CERCANOS);
  });

  const cancelada = $derived(a.estado === 'cancelada');
  const sinPerfil = $derived(sesion.perfil === null);
  let reconociendo = $state(false);

  async function reconocer(): Promise<void> {
    reconociendo = true;
    try {
      await operar('POST', `/api/alarmas/${a.id}/reconocer`);
      avisar(`Alarma reconocida por ${etiquetaPerfil(sesion.perfil)}. Confirma en terreno antes de cerrar.`, 'warn');
    } catch (e) {
      avisar(textoError(e), 'danger');
    }
    reconociendo = false;
  }
</script>

<section
  class="m-2.5 mb-0 rounded-xl bg-mayday-fondo border-[2.5px] border-mayday {compacto
    ? 'flex flex-col items-stretch gap-2 p-2.5'
    : 'flex items-center justify-between gap-4 p-3.5'} {cancelada ? 'border-dashed' : 'border-solid'} {a.estado === 'activa' ? 'mayday-blink' : ''}"
  data-testid="banner-mayday"
  data-estado={a.estado}
  data-alarma={a.id}
  aria-live="assertive"
>
  <div class="flex min-w-0 items-start gap-2 {compacto ? '' : 'items-center gap-3.5'}">
    {#if cancelada}
      <div class="{compacto ? 'px-2 py-1 text-xs' : 'px-3.5 py-2 text-xl'} rounded-lg font-bold tracking-wide shrink-0 bg-superficie text-mayday-texto border-2 border-mayday">CANCELADO</div>
    {:else}
      <div class="{compacto ? 'px-2 py-1 text-xs' : 'px-4 py-2 text-xl'} rounded-lg font-bold tracking-wide shrink-0 bg-mayday text-sobre-mayday">MAYDAY</div>
    {/if}

    <div class="min-w-0 text-mayday-texto">
      <div class="{compacto ? 'text-sm leading-5' : 'text-[20px] lg:text-[22px] leading-7'} font-bold break-words" data-testid="banner-titulo">{titulo}</div>
      {#if (a.cuadrilla_sin_wearable ?? 0) > 0 && a.cuadrilla_dotacion}
        <div class="mt-1 inline-block rounded bg-mayday px-1.5 py-0.5 text-[10px] font-bold leading-tight text-sobre-mayday" data-testid="banner-impacto-dotacion">
          {a.cuadrilla ?? 'Cuadrilla'} · {a.cuadrilla_dotacion} integrantes — {a.cuadrilla_sin_wearable} sin wearable
        </div>
      {/if}
      <div class="{compacto ? 'text-[11px] leading-snug break-words' : 'text-[14px] lg:text-[15px]'} mt-0.5 font-medium">{lineaPosicion}</div>
      <div class="{compacto ? 'text-[10px] leading-snug break-words' : 'text-xs'} mt-0.5 font-medium">
        Activado {horaServidor(a.ts_inicio)}{#if a.incidente_id === null}&nbsp;· sin incidente abierto{/if}
        {#if cercanos !== null}
          · Más cercanos: {cercanos.length ? cercanos.map((c) => `${c.nombre} ${c.metros} m`).join(' · ') : 'Sin compañeros en rango'}
        {/if}
      </div>
      {#if a.estado === 'reconocida'}
        <div class="{compacto ? 'text-[10px]' : 'text-xs'} mt-1 font-bold leading-snug">Reconocido {horaServidor(a.ts_ack)} · perfil {etiquetaPerfil(a.ack_por)} · falta confirmar</div>
      {/if}
      {#if cancelada}
        <div class="{compacto ? 'text-[10px]' : 'text-xs'} mt-1 font-bold leading-snug">
          {#if a.ts_ack}Reconocido {horaServidor(a.ts_ack)} · perfil {etiquetaPerfil(a.ack_por)} ·
          {/if}Cancelado por el bombero {horaServidor(a.ts_cancelacion)} · falta confirmar y cerrar
        </div>
      {/if}
    </div>
  </div>

  <div class="flex shrink-0 gap-1.5 {compacto ? 'flex-wrap' : 'flex-col'}">
    {#if a.estado === 'activa'}
      <button
        type="button"
        class="btn-base btn-alarma px-4 text-sm lg:text-base shadow-sm {compacto ? 'min-h-9 flex-1 basis-[110px] whitespace-nowrap' : ''}"
        disabled={sinPerfil || reconociendo}
        title={sinPerfil ? 'Elige un perfil para operar' : 'Registra hora y perfil; no cierra el mayday'}
        onclick={reconocer}
        data-testid="reconocer"
      >
        Reconocer
      </button>
    {/if}
    <div class="{compacto ? 'contents' : 'flex items-center gap-1.5'}">
      {#if oncentrar && a.posicion !== null}
        <button
          type="button"
          class="btn-base btn-secundario px-3 text-xs lg:text-sm shadow-sm {compacto ? 'min-h-9 flex-1 basis-[76px] whitespace-nowrap' : ''}"
          title="Centrar mapa en este mayday"
          onclick={() => oncentrar(a)}
          data-testid="centrar-mayday"
        >
          Centrar
        </button>
      {/if}
      <button
        type="button"
        class="btn-base btn-secundario px-4 text-sm lg:text-base shadow-sm {compacto ? 'min-h-9 flex-1 basis-[120px] whitespace-nowrap' : ''}"
        disabled={sinPerfil}
        title={sinPerfil ? 'Elige un perfil para operar' : 'Cerrar con "Confirmado por"'}
        onclick={() => abrirModal({ tipo: 'cerrar_mayday', alarma_id: a.id })}
        data-testid="cerrar-mayday"
      >
        Cerrar mayday
      </button>
    </div>
  </div>
</section>
