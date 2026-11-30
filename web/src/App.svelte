<script lang="ts">
  // P0 (andamiaje): página de comprobación de tokens, fuente y tema. Las pantallas del CI
  // (perfil, enlace previo, operativa, RF, cierre) se construyen desde P4.

  type Tema = 'light' | 'dark';

  let tema = $state<Tema>('light');

  $effect(() => {
    document.documentElement.dataset.theme = tema;
  });

  const grupos: { titulo: string; tokens: string[] }[] = [
    {
      titulo: 'Superficies y texto',
      tokens: [
        '--color-fondo-lienzo',
        '--color-fondo-superficie',
        '--color-fondo-superficie-alt',
        '--color-texto-primario',
        '--color-texto-secundario',
        '--color-borde-suave',
        '--color-borde-fuerte',
      ],
    },
    {
      titulo: 'Acción e identidad',
      tokens: ['--color-accion-primaria', '--color-accion-sobre-primaria', '--color-identidad-institucional'],
    },
    {
      titulo: 'Estados',
      tokens: [
        '--color-estado-ok-relleno',
        '--color-estado-ok-fondo',
        '--color-estado-alerta-relleno',
        '--color-estado-alerta-fondo',
        '--color-estado-sin-reporte-trazo',
        '--color-estado-mayday-relleno',
        '--color-estado-mayday-fondo',
      ],
    },
    {
      titulo: 'Mapa',
      tokens: ['--mapa-fondo', '--mapa-curva', '--mapa-grilla', '--mapa-quebrada'],
    },
  ];
</script>

<div class="min-h-screen flex flex-col">
  <header class="h-14 flex items-center gap-3 px-4 border-b border-suave bg-superficie">
    <span class="w-1.5 h-8 rounded-sm bg-institucional" aria-hidden="true"></span>
    <div class="flex flex-col leading-tight">
      <span class="text-[15px] font-bold text-primario">LoRa Beacon</span>
      <span class="text-[12px] font-medium text-secundario">Interfaz del CI · andamiaje (P0)</span>
    </div>
    <button
      type="button"
      class="ml-auto min-h-11 px-4 rounded-lg font-semibold text-[15px] bg-superficie text-primario border-[1.5px] border-fuerte"
      onclick={() => (tema = tema === 'light' ? 'dark' : 'light')}
      data-testid="cambiar-tema"
    >
      {tema === 'light' ? 'Modo oscuro' : 'Modo claro'}
    </button>
  </header>

  <main class="flex-1 p-6 flex flex-col gap-6 max-w-5xl">
    <p class="text-[14px] text-secundario">
      Página de comprobación: tokens de diseño U2, fuente Inter empaquetada y modos claro y oscuro. Las
      pantallas operativas se construyen desde la fase P4.
    </p>

    {#each grupos as grupo (grupo.titulo)}
      <section class="flex flex-col gap-2">
        <h2 class="text-[13px] font-semibold uppercase tracking-wide text-secundario">{grupo.titulo}</h2>
        <ul class="grid grid-cols-2 md:grid-cols-4 gap-2">
          {#each grupo.tokens as token (token)}
            <li class="flex items-center gap-2 p-2 rounded-lg bg-superficie border border-suave">
              <span
                class="w-8 h-8 shrink-0 rounded-md border border-suave"
                style="background-color: var({token})"
                aria-hidden="true"
              ></span>
              <code class="text-[11px] text-primario break-all">{token}</code>
            </li>
          {/each}
        </ul>
      </section>
    {/each}
  </main>
</div>
