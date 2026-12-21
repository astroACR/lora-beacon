<script lang="ts">
  // D92: Onboarding e importación de Cuerpo de Bomberos desde archivo .xlsx formato tipo
  // con vista previa (dry-run), errores fila por fila y descarga de plantilla.
  import { cabecerasToken, url, urlConToken } from '../api/cliente';
  import type { ResultadoImportarCuerpo } from '../api/tipos';
  import { cerrarModal } from '../stores/modal.svelte';
  import { recargarEstado, servidor } from '../stores/servidor.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { avisar } from '../stores/toasts.svelte';
  import Modal from './Modal.svelte';

  let archivo = $state<File | null>(null);
  let bytesArchivo = $state<ArrayBuffer | null>(null);
  let analizando = $state(false);
  let aplicando = $state(false);
  let errorRed = $state<string | null>(null);
  let vistaPrevia = $state<ResultadoImportarCuerpo | null>(null);

  const perfilHeader = $derived(sesion.perfil ?? 'ci');

  async function seleccionarArchivo(e: Event): Promise<void> {
    const input = e.currentTarget as HTMLInputElement;
    const f = input.files?.[0] ?? null;
    archivo = f;
    vistaPrevia = null;
    errorRed = null;
    if (!f) {
      bytesArchivo = null;
      return;
    }
    bytesArchivo = await f.arrayBuffer();
    await ejecutarDryRun(bytesArchivo);
  }

  async function ejecutarDryRun(buf: ArrayBuffer): Promise<void> {
    analizando = true;
    errorRed = null;
    try {
      const r = await fetch(url('/api/cuerpo/importar?dry_run=true'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          'X-Perfil': perfilHeader,
          ...cabecerasToken(),
        },
        body: buf,
      });
      const datos = (await r.json()) as ResultadoImportarCuerpo;
      vistaPrevia = datos;
    } catch (err) {
      errorRed = err instanceof Error ? err.message : 'No se pudo analizar el archivo .xlsx';
    } finally {
      analizando = false;
    }
  }

  async function confirmarImportacion(): Promise<void> {
    if (!bytesArchivo || !vistaPrevia?.valido) return;
    aplicando = true;
    errorRed = null;
    try {
      const r = await fetch(url('/api/cuerpo/importar?dry_run=false'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          'X-Perfil': perfilHeader,
          ...cabecerasToken(),
        },
        body: bytesArchivo,
      });
      const datos = (await r.json()) as ResultadoImportarCuerpo;
      if (!r.ok || !datos.valido) {
        vistaPrevia = datos;
        avisar('El archivo tiene errores de validación.', 'danger');
        return;
      }
      await recargarEstado();
      avisar(`Cuerpo ${datos.cuerpo?.nombre ?? ''} importado (${datos.resumen.padron_total} voluntarios).`, 'ok');
      cerrarModal();
    } catch (err) {
      errorRed = err instanceof Error ? err.message : 'Error al aplicar la importación';
    } finally {
      aplicando = false;
    }
  }
</script>

<Modal
  titulo={servidor.cuerpo ? `Configuración del Cuerpo · ${servidor.cuerpo.sigla}` : 'Configurar Cuerpo de Bomberos'}
  oncerrar={cerrarModal}
  testid="modal-cuerpo"
  ancho="xl"
>
  <div class="space-y-4 text-sm">
    {#if servidor.cuerpo}
      <div class="rounded-xl border border-suave bg-superficie-alt p-3 flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <span
            class="w-3.5 h-8 rounded shrink-0"
            style="background-color: {servidor.cuerpo.color_institucional ?? 'var(--color-institucional)'}"
          ></span>
          <div class="min-w-0">
            <div class="font-bold text-primario truncate">{servidor.cuerpo.nombre} ({servidor.cuerpo.sigla})</div>
            <div class="text-xs text-secundario">
              {[servidor.cuerpo.comuna, servidor.cuerpo.region].filter(Boolean).join(', ') || 'Sin comuna/región'}
              · UTM {servidor.cuerpo.zona_utm}
              · {servidor.companias.length} compañías · {servidor.especialidades.length} especialidades
            </div>
          </div>
        </div>
      </div>
    {:else}
      <div class="rounded-xl border border-accion/40 bg-accion/5 p-3 text-primario">
        <p class="font-semibold">Instalación lista para cualquier Cuerpo de Bomberos de Chile</p>
        <p class="text-xs text-secundario mt-1">
          Descarga la plantilla Excel (.xlsx) con las 5 pestañas (<code>Cuerpo</code>, <code>Companias</code>,
          <code>Oficialidad</code>, <code>Especialidades</code> y <code>Padron</code>), complétala y súbela aquí.
          Antes de aplicar, verás una vista previa de cambios y errores fila por fila.
        </p>
      </div>
    {/if}

    <div class="flex flex-wrap items-center gap-2">
      <a
        href={urlConToken('/api/cuerpo/plantilla.xlsx')}
        download="plantilla_cuerpo_bomberos.xlsx"
        class="h-10 px-3 rounded-lg text-xs font-semibold border border-fuerte bg-superficie-alt text-primario hover:border-accion inline-flex items-center gap-1.5"
        data-testid="descargar-plantilla-xlsx"
      >
        ⬇ Descargar plantilla (.xlsx)
      </a>
      <a
        href={urlConToken('/api/cuerpo/plantilla.xlsx?ejemplo=true')}
        download="cbp_penaflor.xlsx"
        class="h-10 px-3 rounded-lg text-xs font-semibold border border-suave bg-superficie text-secundario hover:text-primario inline-flex items-center gap-1.5"
        data-testid="descargar-ejemplo-penaflor"
      >
        Descargar ejemplo CBP Peñaflor
      </a>
    </div>

    <div class="rounded-xl border-2 border-dashed border-suave bg-superficie-alt p-4">
      <label class="block text-xs font-semibold text-primario mb-2" for="input-cuerpo-xlsx">
        Subir archivo del Cuerpo (.xlsx) — validación previa (dry-run)
      </label>
      <input
        id="input-cuerpo-xlsx"
        type="file"
        accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        class="block w-full text-xs text-primario file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-accion file:text-sobre-accion cursor-pointer"
        onchange={seleccionarArchivo}
        data-testid="input-cuerpo-xlsx"
      />
      {#if archivo}
        <p class="text-[11px] text-secundario mt-1.5">Archivo seleccionado: <strong>{archivo.name}</strong></p>
      {/if}
    </div>

    {#if analizando}
      <p class="text-xs text-secundario font-semibold">Analizando archivo y validando filas…</p>
    {/if}

    {#if errorRed}
      <div class="rounded-lg border border-mayday bg-mayday-fondo p-3 text-xs text-mayday-texto font-semibold">
        {errorRed}
      </div>
    {/if}

    {#if vistaPrevia}
      <div class="space-y-3" data-testid="resultado-dry-run">
        <div
          class="rounded-xl border p-3 text-xs {vistaPrevia.valido
            ? 'border-ok bg-ok-fondo text-ok-texto'
            : 'border-mayday bg-mayday-fondo text-mayday-texto'}"
        >
          <div class="font-bold text-sm">
            {vistaPrevia.valido ? '✓ Archivo válido — listo para importar' : `✕ ${vistaPrevia.errores.length} error(es) encontrado(s)`}
          </div>
          {#if vistaPrevia.cuerpo}
            <div class="mt-1">
              <strong>{vistaPrevia.cuerpo.nombre}</strong> ({vistaPrevia.cuerpo.sigla}) · UTM {vistaPrevia.cuerpo.zona_utm}
            </div>
          {/if}
          <div class="mt-1.5 flex flex-wrap gap-2">
            <span>Compañías: <strong>{vistaPrevia.resumen.companias}</strong></span>
            <span>· Oficialidad: <strong>{vistaPrevia.resumen.oficialidad}</strong></span>
            <span>· Especialidades: <strong>{vistaPrevia.resumen.especialidades}</strong></span>
            <span>· Padrón: <strong>{vistaPrevia.resumen.padron_total}</strong> ({vistaPrevia.resumen.padron_nuevos} nuevos, {vistaPrevia.resumen.padron_actualizados} actualizados, {vistaPrevia.resumen.padron_bajas_logicas} bajas lógicas)</span>
          </div>
        </div>

        {#if vistaPrevia.advertencias.length > 0}
          <div class="rounded-lg border border-alerta bg-alerta-fondo p-2.5 text-xs text-alerta-texto space-y-1">
            {#each vistaPrevia.advertencias as adv}
              <div>⚠ {adv}</div>
            {/each}
          </div>
        {/if}

        {#if vistaPrevia.errores.length > 0}
          <div class="border border-suave rounded-lg overflow-hidden max-h-56 overflow-y-auto">
            <table class="w-full text-left text-xs">
              <thead class="bg-superficie-alt text-secundario border-b border-suave">
                <tr>
                  <th class="px-2.5 py-1.5">Hoja</th>
                  <th class="px-2.5 py-1.5">Fila</th>
                  <th class="px-2.5 py-1.5">Campo</th>
                  <th class="px-2.5 py-1.5">Error</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-suave">
                {#each vistaPrevia.errores as err}
                  <tr>
                    <td class="px-2.5 py-1.5 font-semibold">{err.hoja}</td>
                    <td class="px-2.5 py-1.5 tabular-nums">{err.fila}</td>
                    <td class="px-2.5 py-1.5 font-mono text-[11px]">{err.campo}</td>
                    <td class="px-2.5 py-1.5 text-mayday-texto">{err.mensaje}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        {/if}
      </div>
    {/if}
  </div>

  {#snippet pie()}
    <button
      type="button"
      class="h-11 px-4 rounded-lg text-sm font-semibold border border-suave bg-superficie-alt text-primario cursor-pointer"
      onclick={cerrarModal}
    >
      Cerrar
    </button>
    <button
      type="button"
      class="h-11 px-5 rounded-lg text-sm font-bold bg-accion text-sobre-accion cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
      disabled={!vistaPrevia?.valido || aplicando}
      onclick={confirmarImportacion}
      data-testid="confirmar-importar-cuerpo"
    >
      {aplicando ? 'Importando…' : 'Confirmar e importar'}
    </button>
  {/snippet}
</Modal>
