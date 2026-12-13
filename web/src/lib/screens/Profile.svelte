<script lang="ts">
  // Pantalla 1: elección de perfil sin contraseña (SW-UI-02, D14) y desbloqueo del audio (SW-UI-09).
  // A3: el modo sombra ya no se elige aquí; es un atributo del incidente al abrirlo.
  // A4: no se elige entre "incidente abierto" y "nuevo": lo decide el servidor.
  // A26: un mayday, con o sin incidente, también se ve en esta pantalla.
  import type { Perfil } from '../api/tipos';
  import { desbloquear } from '../audio.svelte';
  import AvisoModoSombra from '../components/AvisoModoSombra.svelte';
  import PilaMayday from '../components/PilaMayday.svelte';
  import { horaServidor } from '../formato';
  import { servidor } from '../stores/servidor.svelte';
  import { cambiarTema, elegirPerfil, fijarRolPantalla, sesion } from '../stores/sesion.svelte';
  import { incidente } from '../vista';

  const inc = $derived(incidente(servidor.entidades));

  const PERFILES: { id: Perfil; titulo: string; detalle: string; boton: string; primario: boolean }[] = [
    {
      id: 'ci',
      titulo: 'Comandante del Incidente (CI)',
      detalle: 'Abre en Vista Operativa · Mapa topográfico, cuadrillas, tiempos y gestión de mayday.',
      boton: 'Entrar como CI →',
      primario: true,
    },
    {
      id: 'ayudante_general',
      titulo: 'Ayudante General',
      detalle: 'Abre en Vista Operativa · Apoyo al CI en asignación de cuadrillas, tareas y cierres.',
      boton: 'Entrar →',
      primario: false,
    },
    {
      id: 'operador_rf',
      titulo: 'Operador de RF',
      detalle: 'Abre en Vista Técnica RF · Estado de gateway USB, repetidores, batería y uso del canal.',
      boton: 'Entrar a RF →',
      primario: false,
    },
  ];

  function entrar(p: Perfil): void {
    desbloquear(); // el toque que elige el perfil habilita el audio (SW-UI-09)
    elegirPerfil(p, inc !== null, sesion.rolPantalla);
  }
</script>

<div class="min-h-screen flex flex-col bg-lienzo">
  <div class="h-2 w-full shrink-0 bg-institucional" data-testid="franja-institucional"></div>

  <div class="w-full max-w-5xl mx-auto px-4 pt-2"><PilaMayday /></div>

  <main class="flex-1 flex items-center justify-center p-4">
    <div class="w-full max-w-2xl bg-superficie border border-suave rounded-2xl p-6 sm:p-8 shadow-sm" data-testid="pantalla-perfil">
      <div class="flex items-center justify-between gap-4 mb-6">
        <div>
          <span class="inline-block px-2.5 py-0.5 rounded text-xs font-bold uppercase tracking-wider mb-2 bg-superficie-alt text-secundario">
            Bomberos de Chile · Sistema SCI V1 Forestal
          </span>
          <h1 class="text-2xl sm:text-3xl font-bold text-primario">LoRa Beacon · Contabilidad de Personal</h1>
          <p class="text-sm text-secundario mt-1">Selecciona tu perfil operativo para iniciar sesión local y habilitar las alertas sonoras.</p>
        </div>
        <button type="button" class="btn-base btn-secundario px-3 text-xs shrink-0" onclick={cambiarTema} data-testid="cambiar-tema">
          {sesion.tema === 'light' ? '☾ Modo Oscuro' : '☀ Modo Claro'}
        </button>
      </div>

      <div class="mb-6 p-4 rounded-xl bg-superficie-alt border border-suave space-y-2" data-testid="estado-servidor">
        <span class="text-xs font-bold uppercase tracking-wider text-secundario">Estado del incidente en servidor local:</span>
        {#if !servidor.cargado}
          <p class="text-sm font-semibold text-primario">
            {servidor.conexion === 'sin_conexion' ? 'Sin conexión con el servidor local. Reintentando…' : 'Conectando con el servidor local…'}
          </p>
        {:else if inc}
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-bold text-sm text-primario">Incidente abierto: {inc.nombre || 'Pendiente de asignar nombre'}</span>
            <span class="text-xs text-secundario">desde las {horaServidor(inc.inicio)}</span>
            {#if inc.modo_sombra}<AvisoModoSombra />{/if}
          </div>
          <p class="text-xs text-secundario">Al entrar verificas los nodos y pasas directo a la operación.</p>
        {:else}
          <p class="font-bold text-sm text-primario">Sin incidente abierto</p>
          <p class="text-xs text-secundario">Al entrar abres el incidente y pasas por el enlace previo obligatorio de wearables.</p>
        {/if}
      </div>

      <div class="mb-5 p-3 rounded-xl bg-superficie-alt border border-suave space-y-2" data-testid="selector-rol-pantalla">
        <div class="text-xs font-bold uppercase tracking-wider text-secundario">Rol de esta pantalla:</div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
          <button
            type="button"
            class="btn-base text-xs justify-start px-3 {sesion.rolPantalla === 'principal' ? 'btn-primario' : 'btn-secundario'}"
            onclick={() => fijarRolPantalla('principal')}
            aria-pressed={sesion.rolPantalla === 'principal'}
            data-testid="rol-pantalla-principal"
          >
            Pantalla 1 · Mapa principal (Default)
          </button>
          <button
            type="button"
            class="btn-base text-xs justify-start px-3 {sesion.rolPantalla === 'secundaria' ? 'btn-primario' : 'btn-secundario'}"
            onclick={() => fijarRolPantalla('secundaria')}
            aria-pressed={sesion.rolPantalla === 'secundaria'}
            data-testid="rol-pantalla-secundaria"
          >
            Pantalla 2 · Personal y RF
          </button>
        </div>
        <p class="text-xs text-secundario">
          En 1 pantalla usas todos los paneles desde Pantalla 1. Si conectas una Pantalla 2, el mapa principal se expande solo.
        </p>
      </div>

      <div class="space-y-3">
        <div class="text-xs font-bold uppercase tracking-wider text-secundario">Elige tu rol (sin contraseña):</div>
        {#each PERFILES as p (p.id)}
          <button
            type="button"
            class="w-full p-4 rounded-xl border-2 border-suave hover:border-fuerte bg-superficie flex items-center justify-between gap-3 text-left cursor-pointer transition disabled:opacity-50 disabled:cursor-not-allowed"
            onclick={() => entrar(p.id)}
            disabled={!servidor.cargado}
            data-testid="perfil-{p.id}"
          >
            <div>
              <div class="text-lg font-bold text-primario">{p.titulo}</div>
              <div class="text-sm text-secundario">{p.detalle}</div>
            </div>
            <span class="btn-base shrink-0 {p.primario ? 'btn-primario' : 'btn-secundario'}">{p.boton}</span>
          </button>
        {/each}
      </div>
    </div>
  </main>
</div>
