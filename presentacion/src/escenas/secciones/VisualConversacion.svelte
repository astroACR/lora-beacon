<script lang="ts">
  // Sección 6 ("Conversación"): cierre orientado a la Comandancia de Peñaflor con dos bloques
  // claros: qué se solicita hoy (G0 y enlace con GTO) y los 5 puntos operativos a validar juntos.
  const PEDIDOS = [
    {
      codigo: 'G0 · T0.2',
      titulo: 'Autorización institucional escrita',
      detalle: 'Respaldo de Comandancia y consentimiento informado antes de iniciar ensayos con voluntarios.',
    },
    {
      codigo: 'T0.7',
      titulo: 'Reunión técnica con la operativa del GTO',
      detalle: 'Una sesión breve para cerrar montaje forestal, formatos SCI y parámetros de operación.',
    },
  ];

  const VALIDACIONES = [
    {
      num: '01',
      tema: 'Montaje del wearable en forestal',
      pregunta: '¿Dónde llevarlo sin modificar el EPP (p. ej. mochila de hidratación) dejando el botón accesible con guantes?',
    },
    {
      num: '02',
      tema: 'Formato oficial SCI 211 y 204',
      pregunta: '¿Qué campos obligatorios exige la versión vigente que usa el Cuerpo para exportar desde el servidor?',
    },
    {
      num: '03',
      tema: 'Organización y rotación de cuadrillas',
      pregunta: '¿Cuál es el mínimo real por cuadrilla y el tiempo estándar de rotación en forestal (T_zona)?',
    },
    {
      num: '04',
      tema: 'Red WiFi y tablets del puesto de mando',
      pregunta: '¿Qué router/hotspot y tablets Android hay disponibles en el PM para conectar la interfaz sin internet?',
    },
    {
      num: '05',
      tema: 'Pruebas en ejercicios y modo sombra',
      pregunta: 'Validar primero en ejercicio controlado (G2) y luego observar en modo sombra sin interferir la operación.',
    },
  ];
</script>

<div class="escena-conversacion">
  <section class="bloque pedido">
    <span class="rotulo">Qué necesitamos hoy de la Comandancia</span>
    <div class="lista-pedidos">
      {#each PEDIDOS as p, i (p.codigo)}
        <article class="card-pedido" style:--i={i}>
          <span class="codigo">{p.codigo}</span>
          <h3>{p.titulo}</h3>
          <p>{p.detalle}</p>
        </article>
      {/each}
    </div>
    <div class="regla-oro">
      <strong>Compromiso operativo:</strong> durante toda la validación nadie toma decisiones con el sistema (modo sombra visible en pantalla) y ningún EPP se perfora ni modifica.
    </div>
  </section>

  <section class="bloque validar">
    <span class="rotulo">5 puntos operativos a validar juntos</span>
    <ol class="lista-validar">
      {#each VALIDACIONES as v, i (v.num)}
        <li style:--i={i}>
          <span class="num">{v.num}</span>
          <div>
            <strong>{v.tema}</strong>
            <p>{v.pregunta}</p>
          </div>
        </li>
      {/each}
    </ol>
  </section>
</div>

<style>
  .escena-conversacion {
    display: grid;
    grid-template-columns: 0.9fr 1.15fr;
    gap: 1.4em;
    height: 100%;
    align-items: stretch;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .bloque {
    border-radius: 12px;
    border: 1px solid #1e242d;
    background: #0a0d12;
    padding: 1.4em 1.5em;
    display: flex;
    flex-direction: column;
    gap: 1em;
  }
  .bloque.pedido {
    border-color: rgba(138, 180, 248, 0.35);
    background: linear-gradient(165deg, rgba(31, 95, 191, 0.14) 0%, #0a0d12 72%);
  }

  .rotulo {
    font-size: 0.78em;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--azul-300);
  }
  .validar .rotulo {
    color: var(--gris-300);
  }

  .lista-pedidos {
    display: grid;
    gap: 0.9em;
  }

  .card-pedido {
    padding: 1.1em 1.2em;
    border-radius: 10px;
    border: 1px solid #242d3a;
    background: rgba(10, 12, 16, 0.78);
    display: grid;
    gap: 0.35em;
    animation: entrar 0.55s cubic-bezier(0.2, 0.7, 0.2, 1) calc(var(--i) * 120ms) both;
  }

  .codigo {
    font-size: 0.74em;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--azul-300);
  }
  h3 {
    margin: 0;
    font-size: 1.1em;
    color: var(--gris-0);
  }
  p {
    margin: 0;
    font-size: 0.88em;
    line-height: 1.42;
    color: var(--gris-300);
  }

  .regla-oro {
    margin-top: auto;
    padding: 0.9em 1.1em;
    border-radius: 8px;
    border: 1px solid rgba(255, 209, 102, 0.28);
    background: rgba(61, 40, 0, 0.35);
    font-size: 0.84em;
    line-height: 1.45;
    color: var(--ambar-100);
  }

  .lista-validar {
    margin: 0;
    padding: 0;
    list-style: none;
    display: grid;
    gap: 0.7em;
  }
  .lista-validar li {
    display: grid;
    grid-template-columns: 2.1em 1fr;
    gap: 0.6em;
    align-items: start;
    padding: 0.7em 0.85em;
    border-radius: 8px;
    border: 1px solid #191f28;
    background: #0d1016;
    animation: entrar 0.55s cubic-bezier(0.2, 0.7, 0.2, 1) calc(var(--i) * 90ms) both;
  }
  .num {
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    color: var(--azul-300);
    font-size: 0.9em;
    padding-top: 0.1em;
  }
  .lista-validar strong {
    display: block;
    color: var(--gris-0);
    font-size: 0.94em;
    margin-bottom: 0.15em;
  }

  @keyframes entrar {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
  }
</style>
