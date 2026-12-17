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
  class="m-2.5 mb-0 rounded-xl {compacto ? 'p-2.5 gap-3' : 'p-3.5 gap-4'} flex items-center justify-between shrink-0 bg-mayday-fondo border-[2.5px] border-mayday {cancelada
    ? 'border-dashed'
    : 'border-solid'} {a.estado === 'activa' ? 'mayday-blink' : ''}"
  data-testid="banner-mayday"
  data-estado={a.estado}
  data-alarma={a.id}
  aria-live="assertive"
>
  <div class="flex items-center {compacto ? 'gap-2.5' : 'gap-3.5'} min-w-0">
    {#if cancelada}
      <div class="{compacto ? 'px-2.5 py-1.5 text-base' : 'px-3.5 py-2 text-xl'} rounded-lg font-bold tracking-wide shrink-0 bg-superficie text-mayday-texto border-2 border-mayday">CANCELADO</div>
    {:else}
      <div class="{compacto ? 'px-3 py-1.5 text-base' : 'px-4 py-2 text-xl'} rounded-lg font-bold tracking-wide shrink-0 bg-mayday text-sobre-mayday">MAYDAY</div>
    {/if}

    <div class="min-w-0 text-mayday-texto">
      <div class="{compacto ? 'text-[18px] lg:text-[20px] leading-6' : 'text-[20px] lg:text-[22px] leading-7'} font-bold line-clamp-2 break-words" data-testid="banner-titulo">{titulo}</div>
      {#if a.posible_reinicio_nodo}
        <div
          class="text-xs font-bold mt-0.5 px-2 py-0.5 rounded inline-block bg-alerta text-sobre-alerta"
          data-testid="banner-posible-reinicio"
        >
          Posible reinicio del wearable (latido sin mayday recibido) — confirmar por voz o visual antes de cerrar
        </div>
      {/if}
      {#if (a.cuadrilla_sin_wearable ?? 0) > 0 && a.cuadrilla_dotacion}
        <div class="text-xs font-bold mt-0.5 px-2 py-0.5 rounded inline-block bg-mayday text-sobre-mayday" data-testid="banner-impacto-dotacion">
          {a.cuadrilla ?? 'Cuadrilla'} · {a.cuadrilla_dotacion} integrantes — {a.cuadrilla_sin_wearable} sin wearable
        </div>
      {/if}
      <div class="text-[14px] lg:text-[15px] font-medium mt-0.5">{lineaPosicion}</div>
      <div class="text-xs font-medium mt-0.5">
        Activado {horaServidor(a.ts_inicio)}{#if a.incidente_id === null}&nbsp;· sin incidente abierto{/if}
        {#if cercanos !== null}
          · Más cercanos: {cercanos.length ? cercanos.map((c) => `${c.nombre} ${c.metros} m`).join(' · ') : 'Sin compañeros en rango'}
        {/if}
      </div>
      {#if a.estado === 'reconocida'}
        <div class="text-xs font-bold mt-1">Reconocido {horaServidor(a.ts_ack)} · perfil {etiquetaPerfil(a.ack_por)} · falta confirmar</div>
      {/if}
      {#if cancelada}
        <div class="text-xs font-bold mt-1">
          {#if a.ts_ack}Reconocido {horaServidor(a.ts_ack)} · perfil {etiquetaPerfil(a.ack_por)} ·
          {/if}Cancelado por el bombero {horaServidor(a.ts_cancelacion)} · falta confirmar y cerrar
        </div>
      {/if}
    </div>
  </div>

  <div class="shrink-0 flex flex-col gap-1.5">
    {#if a.estado === 'activa'}
      <button
        type="button"
        class="btn-base btn-alarma px-4 text-sm lg:text-base shadow-sm"
        disabled={sinPerfil || reconociendo}
        title={sinPerfil ? 'Elige un perfil para operar' : 'Registra hora y perfil; no cierra el mayday'}
        onclick={reconocer}
        data-testid="reconocer"
      >
        Reconocer
      </button>
    {/if}
    <div class="flex items-center gap-1.5">
      {#if oncentrar && a.posicion !== null}
        <button
          type="button"
          class="btn-base btn-secundario px-3 text-xs lg:text-sm shadow-sm"
          title="Centrar mapa en este mayday"
          onclick={() => oncentrar(a)}
          data-testid="centrar-mayday"
        >
          Centrar
        </button>
      {/if}
      <button
        type="button"
        class="btn-base btn-secundario px-4 text-sm lg:text-base shadow-sm"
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
