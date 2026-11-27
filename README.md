# LoRa Beacon

Sistema de contabilidad y localización de bomberos con beacons wearables. Proyecto de título (tesis de investigación aplicada, ~12 meses).

Un wearable **autónomo** entrega al comandante del incidente contabilidad automática del personal (quién está, desde cuándo, estado y alarmas) y da a los equipos RIT una herramienta de distancia y dirección para encontrar a un bombero caído. Complementa el SCI y el PASS; no los reemplaza.

| Capa | Qué resuelve | Tecnología |
|---|---|---|
| A. Contabilidad | Latido, mayday, inmovilidad, entradas y salidas | Meshtastic sobre LoRa 915–928 MHz + ancla de acceso (BLE + UWB) |
| B. Ubicación gruesa | Dónde aproximadamente | GNSS en forestal; ancla + barómetro en estructural |
| C. Búsqueda RIT | Distancia y dirección en los últimos metros | UWB (TWR + PDoA), al estilo AirTag |

## Estructura

```
lora-beacon/
├── README.md                        este archivo
├── CLAUDE.md                        contexto e instrucciones para agentes de coding
├── docs/
│   ├── contexto-proyecto.md         prompt de contexto del proyecto
│   ├── plan-de-desarrollo.md        plan completo: requisitos, decisiones, fases, riesgos, referencias
│   ├── resumen-investigacion.md     hallazgos clave y correcciones conceptuales
│   └── presupuesto/
│       ├── presupuesto-prototipado.md
│       └── presupuesto.csv          exportación de la planilla (valores al 26-11-2026)
└── artifacts/
    ├── plan-beacons-bomberos.html   plan interactivo (página autocontenida)
    ├── maqueta-ci.html              maqueta de la pantalla del CI en la tablet (página autocontenida)
    └── plan-web/                    servidor de desarrollo y empaquetado de esas páginas (Vite)
```

## Artefactos

Las dos páginas son la fuente: HTML con CSS y JS en línea, sin dependencias salvo las fuentes de Google. Se pueden abrir directo en el navegador o editarse a mano.

- **Plan interactivo** (`artifacts/plan-beacons-bomberos.html`): escena animada del incidente, diagrama de arquitectura, calculadora del intervalo de reporte, cronograma, lista de tareas y matriz de riesgos.
- **Maqueta del CI** (`artifacts/maqueta-ci.html`): pantalla de la tablet con vista Mapa y vista Personal para los eventos forestal, estructural y mayday + RIT.
- **Servirlas o empaquetarlas** desde `artifacts/plan-web/`:
  ```bash
  cd artifacts/plan-web
  npm install
  npm run dev       # sirve artifacts/; la raíz redirige al plan, la maqueta está en /maqueta-ci.html
  npm run build     # copia minificada de ambas páginas en dist/
  npm run preview   # sirve dist/
  ```
- **Planilla de presupuesto** (con fórmulas): https://claude.ai/artifact/HM77QhHeYNyTrwANenDZCx

## Estado

Fase 0 (formalización): profesor guía, comité de ética, autorización de la comandancia, consulta a fabricantes de EPP y permiso experimental de SUBTEL. Ver `docs/plan-de-desarrollo.md`, sección 8.
