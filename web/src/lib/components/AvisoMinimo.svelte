<script lang="ts">
  // D80: una cuadrilla con menos de N_mín_cuadrilla integrantes (D74) se arma y se despliega igual;
  // la interfaz avisa con la cantidad y el mínimo, sin bloquear. Forma (▲) + color + texto.
  interface Props {
    integrantes: number;
    minimo: number;
  }
  let { integrantes, minimo }: Props = $props();
</script>

{#if integrantes < minimo}
  <div class="p-2.5 rounded-lg text-xs font-semibold bg-alerta-fondo text-alerta-texto border border-alerta flex gap-2" role="status" data-testid="aviso-minimo">
    <span aria-hidden="true">▲</span>
    <span>
      {integrantes === 1 ? '1 integrante' : `${integrantes} integrantes`}; el mínimo es {minimo} (N_mín_cuadrilla). Se puede armar y desplegar igual: el aviso queda en
      la bitácora al desplegar.
    </span>
  </div>
{/if}
