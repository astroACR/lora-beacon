---
name: sincronizar-notion
description: Fuerza bajo demanda la sincronización Repo ↔ Notion para LoRa Beacon: revisa commits y cambios recientes en el repositorio y actualiza el Panel de Sincronización, Decisiones, Hitos y ERS Viva en Notion.
---

# Sincronizar Repo ↔ Notion (`lora-beacon`)

Usa este procedimiento cuando el usuario pida forzar una actualización en Notion, conciliar cambios recientes del repositorio con Notion, o invocar `/sincronizar-notion`.

## Destinos canónicos en Notion

Usa siempre `instructions_version="0.0.7"` en todas las llamadas a Notion MCP (o la versión vigente en la guía operativa):

- **Agent Operating Guide:** `https://app.notion.com/p/42c7541cea5981a79772cae5bea98a64`
- **LoRa Beacon — Centro de Proyecto (Panel de Sincronización):** `https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3`
- **ERS Viva:** `https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407`
- **Decisiones (Anexo F):** `collection://42c7541c-ea59-81be-9423-000b76555965`
- **Hitos y Tareas:** `collection://42c7541c-ea59-813e-88f0-000bbd2b43de`
- **Bitácora de Pruebas:** `collection://42c7541c-ea59-8143-bd3f-000b6568a815`
- **Presupuesto y BOM:** `collection://42c7541c-ea59-8194-8c61-000bb76a7e20`
- **Pendientes y Validación GTO:** `collection://42c7541c-ea59-8197-88c5-000bf51cbf04`

## Pasos de ejecución

1. **Leer estado actual en Notion:**
   - Haz `notion-fetch` sobre la **Agent Operating Guide** y sobre **LoRa Beacon — Centro de Proyecto** para ver hasta qué commit/fecha está sincronizado el **Panel de Sincronización Repo ↔ Notion**.
2. **Inspeccionar cambios en el repositorio:**
   - Ejecuta `git status --short` y `git log -n 10 --oneline` para detectar commits nuevos o cambios en el working tree desde la última revisión registrada en el panel.
   - Revisa resúmenes (`git show --stat <commit>` o `git diff --stat`) en `server/`, `web/`, `proto/`, `presentacion/`, `docs/` y `config/`.
3. **Evaluar impacto en gestión y documentación viva:**
   - **Decisiones nuevas (`DXX`):** si hay decisiones aprobadas en commits o handoffs que aún no están en **Decisiones (Anexo F)**, créalas como filas nuevas (nunca edites una decisión histórica existente).
   - **Contratos y arquitectura (`proto/`, migraciones SQL, endpoints):** si cambian tablas, mensajes o flujos, anota el impacto sobre `Anexo B2/B3/B4` o requisitos en **ERS Viva** (y actualízala si corresponde o si el usuario pidió conciliación completa).
   - **Hitos y tareas:** si una fase (`P0–P8`, `FW0–FW7`) o tarea (`T0.1–T7.1`) avanzó o se cerró, actualiza su estado en **Hitos y Tareas**.
4. **Actualizar el Panel de Sincronización:**
   - Usa `notion-update-page` (`update_content`) en **LoRa Beacon — Centro de Proyecto** agregando una entrada concisa con la fecha y hora actual (sin duplicar entradas previas).
   - Si no hubo cambios nuevos desde la última revisión, deja constancia en una sola línea (ej. `- <date start="YYYY-MM-DD" /> (HH:MM) — Sin cambios nuevos en el repositorio (\`hash\`).`).
5. **Verificar actualizaciones de Notion MCP (opcional, sin editar solo):**
   - Llama a `notion-get-setup-guide` con `guide_name="updates"`. Si hay una versión más nueva que la registrada en la guía operativa, informa las diferencias al usuario sin modificar la guía ni sus instrucciones automáticamente.

## Reglas de seguridad (obligatorias)

- **Nunca** subas código fuente completo, credenciales/secretos (`*.local.*`, llaves de firma APK) ni datos personales (PII) de voluntarios a Notion.
- Solo guarda métricas agregadas, resumen de cambios, decisiones, hitos y referencias a archivos del repo.
- Si Notion MCP devuelve un error de sesión o red, muestra en el chat el resumen pendiente de guardar sin inventar escrituras exitosas.
