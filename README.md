# LoRa Beacon

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

Sistema autónomo y sin internet que le entrega al comandante del incidente (CI) la contabilidad automática del personal desplegado: quién está, desde cuándo, en qué estado y con qué tarea.

Proyecto de título de Diego Acuña, bombero voluntario. Es una tesis de investigación aplicada de la Universidad Andrés Bello (diciembre de 2026 a noviembre de 2027), pensada para llegar a ser un producto.

## El problema

En un incendio, el CI lleva la cuenta de su gente por radio, de memoria y en papel. Si un bombero queda inmovilizado o pierde la comunicación, nadie se entera de inmediato, y en un incendio forestal las distancias complican todavía más el control.

LoRa Beacon apoya ese trabajo. **Complementa** el Sistema de Comando de Incidentes (SCI) y la alarma personal (PASS); **no los reemplaza**.

## Cómo funciona

- Cada bombero lleva un **equipo pequeño y autónomo**, sin teléfono ni radio, que informa su posición y su estado por radio de largo alcance.
- Tiene un **botón de mayday** que avisa al puesto de mando en segundos. El mismo equipo avisa si el bombero queda inmóvil o deja de reportar.
- **Repetidores** instalados en terreno extienden el alcance de la red.
- En el puesto de mando, una **laptop** recibe los datos y muestra una página en la laptop o en una tablet, con mapa y lista del personal. Funciona sin internet.
- Desde la tablet, el CI arma **cuadrillas**, asigna tareas y ve el tiempo de despliegue de cada bombero. Al cerrar el incidente, exporta los registros SCI 211 (llegadas) y SCI 204 (asignaciones).

## Alcance por versiones

| Versión | Escenario | Qué agrega | Prioridad |
|---|---|---|---|
| **V1** | Incendio forestal | Contabilidad del personal, mayday, inmovilidad, mapa, cuadrillas y tareas | Principal |
| **V2** | Incendio estructural | Registro de entrada y salida de estructuras, piso aproximado dentro del edificio | Etapas finales |
| **V3** | Búsqueda RIT | Herramienta de distancia y dirección para encontrar a un bombero caído | Etapas finales |

**Fuera de alcance** (ideas para el futuro, en **Brainstorming y Fuera de Alcance** en Notion): zonas de seguridad y rutas de escape, modo evacuación y registro automático de accesos.

## Objetivos

La tesis busca demostrar con mediciones:

- **H1. Confiabilidad en forestal:** al menos el 95 % de las posiciones llegan al puesto de mando.
- **H3. Búsqueda RIT:** con la herramienta, los equipos RIT encuentran más rápido a un bombero caído que sin ella (prueba comparativa).
- **H4. Piso en estructuras:** el sistema acierta el piso en al menos el 90 % de los casos.
- **Usabilidad:** los comandantes evalúan la interfaz con un puntaje SUS de 70 o más.

Toda prueba con personas parte con la autorización del comité de ética y de la comandancia. Antes de usar el sistema en incidentes reales hay una etapa de **modo sombra**: el sistema registra todo, pero nadie toma decisiones con él.

## Etapas

1. **Formalización** (dic–feb): profesor guía, ética, autorizaciones y fondos.
2. **V1 en banco y en terreno** (dic–may): prototipos, interfaz del CI y ejercicio forestal con el GTO.
3. **Evaluación de la interfaz con comandantes** (may–jun). El modo sombra se hace cuando haya una carcasa resistente.
4. **V2, V3 y hardware propio** (jun–sep): pruebas estructurales, búsqueda RIT, placa propia y ensayos térmicos.
5. **Cierre** (oct–nov): análisis y redacción de la tesis.

## Documentación

La documentación de gestión, la **ERS Viva**, decisiones (`D1–D128+`), hitos, presupuesto, bitácora de pruebas y validación con el GTO viven en **Notion** ([LoRa Beacon — Centro de Proyecto](https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3)). El repositorio conserva únicamente el código, contratos y guías técnicas de desarrollo:

| Documento | Contenido |
|---|---|
| `CLAUDE.md` | Contexto, reglas de frontera (Git vs. Notion) e instrucciones para asistentes de IA. |
| `CHANGELOG.md` / `SECURITY.md` | Historial de versiones (SemVer) y política de seguridad, secretos y privacidad. |
| `AGENTS.md` / `docs/agentes/` | Reglas para los agentes de código, estado del repo y bitácora técnica. |
| `docs/arquitectura.md` | Diagramas C4, flujo de ingesta en tiempo real y modelo ER (21 tablas SQLite). |
| `docs/api/` | Contrato HTTP REST (`openapi.json`) y especificación SSE (`sse-eventos.md`). |
| `docs/operacion/` | Runbook de Puesto de Mando, guías rápidas (CI / Operador RF), privacidad (Ley 21.719), SOP de flasheo y checklist de cuartel. |
| `docs/bitacora-ui.md` | Bitácora de los cambios de la interfaz del CI, con los antecedentes de diseño. |
| `docs/handoff-firmware.md` / `docs/firmware-confiabilidad.md` | Contrato del servidor hacia el firmware, máquinas de estado, watchdog/NVM y cumplimiento GPL-3.0. |
| `docs/handoff-pcb-revb.md` / `docs/hardware-fmea.md` | Diseño de la placa propia (Rev B) y análisis de modos de fallo (FMEA). |
| `hardware/` | Estructura versionada de KiCad, mBOM (`hardware/rev-b/bom.csv`) y CAD. |
| `proto/` | ICD del puerto privado 300 (`lorabeacon.proto`, Formato 2, y 24 vectores verificables). |
| `docs/plan-prototipo-ci.md` / `docs/plan-firmware.md` | Planes por fases del servidor/UI (`P0–P8`) y del firmware (`FW0–FW7`). |
| `docs/plantillas/` | Actas de pruebas de banco (`B-01` a `B-11`) y reportes de ensayo de hardware. |
| `presentacion/` | Presentación web interactiva offline (Svelte 5 + Vite). |

## Licencia

Este proyecto está licenciado bajo la **GNU General Public License v3.0 (GPLv3)**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
