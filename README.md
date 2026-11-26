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
    ├── plan-beacons-bomberos.html   plan interactivo (página autocontenida; abrir en el navegador)
    └── plan-web/                    código fuente de esa página (React + Tailwind + shadcn/ui)
```

## Artefactos

- **Plan interactivo:** abre `artifacts/plan-beacons-bomberos.html` en cualquier navegador. Incluye diagrama de arquitectura, calculadora del intervalo de reporte, cronograma, lista de tareas y matriz de riesgos.
- **Para reconstruir la página** desde `artifacts/plan-web/`:
  ```bash
  cd artifacts/plan-web
  npm install
  npm run build     # genera dist/index.html autocontenido
  ```
- **Planilla de presupuesto** (con fórmulas): https://claude.ai/artifact/HM77QhHeYNyTrwANenDZCx

## Estado

Fase 0 (formalización): profesor guía, comité de ética, autorización de la comandancia, consulta a fabricantes de EPP y permiso experimental de SUBTEL. Ver `docs/plan-de-desarrollo.md`, sección 8.
