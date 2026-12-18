# Bitácora de agentes

Libro de novedades entre sesiones de Antigravity, Claude Code y los cambios manuales de Diego. **Solo se agregan entradas al final; nunca se edita ni se borra una anterior.** Protocolo en `AGENTS.md`. Si el archivo pasa de ~1.000 líneas, Diego lo archiva por mes (`BITACORA-AAAA-MM.md`).

## Plantilla (máximo ~20 líneas por entrada)

```markdown
## B-0000 · AAAA-MM-DD · agente (modelo) | Diego (manual)
**Tarea:** T#.# · fase P#/FW# · **D##:** … · **Commits:** hash, hash
**Objetivo:** una línea.
**Hecho:**
- archivo o carpeta: qué cambió y por qué, en una línea.
**Verificación:** comando → resultado (verificado | inferencia | por verificar)
**Desviaciones:** ninguna | qué se adelantó o se apartó del plan y por qué.
**Pendiente / siguiente paso:** …
**Preguntas para Diego:** …
**Contexto fuera del repo:** resumen del plan o walkthrough del agente, si existió.
**Turno:** cerrado por Diego | abierto — pendiente de cierre
```

---

## B-0000 · 2026-12-17 · línea base (reconciliación, Claude)
**Tarea:** reconciliación integral repo ↔ Notion · **D##:** D103–D109 · **Commits:** hasta `f8d7de6` (último de `main`)
**Objetivo:** punto de partida común para que ningún agente tenga que re-analizar el repo entero.
**Hecho (resumen del informe del 17-12, guardado fuera del repo por Diego):**
- Hasta el 17-12 casi todos los cambios los hizo Antigravity; 75 conflictos detectados (4 críticos). Notion se puso al día con D1–D102 y se registraron D103–D109.
- Estado real: servidor maduro pero con C-001 (procesador muere en silencio ante error SQLite); interfaz web OK, APK nunca compilada; firmware solo FW0–FW2 (mayday no existe); protocolo Formato 2 consistente; hardware Rev A solo CAD; `docs/` atrasado (flasheo y handoff de firmware siguen en MediumFast/TRACKER/Formato 1).
- `docs/especificacion-requerimientos.md` se borró en `9b1c824` (04-12); su texto está en `git show 9b1c824^:docs/especificacion-requerimientos.md`.
- Ramas locales sobrantes (`swarm-p5b-8dc7952c`, `subagent-Phase-P7-…`) ya están fusionadas en `main`; limpieza pendiente de Diego.
**Verificación:** según el informe (verificado allí); no re-ejecutado en esta entrada.
**Pendiente / siguiente paso:** ver `ESTADO.md`.
**Turno:** cerrado por Diego

## B-0001 · 2026-12-17 · claude-code (Opus 5.5)
**Tarea:** método de trabajo compartido entre agentes · **D##:** D105, D110 · **Commits:** ninguno (Diego hace commit)
**Objetivo:** cumplir D105 y dejar un protocolo común de contexto entre Antigravity y Claude Code.
**Hecho:**
- `AGENTS.md` (nuevo): reglas comunes, protocolo de sesión con cierre de turno por Diego, formato de commit y glosario. Trae lo vigente de `CLAUDE.md` más D103–D108.
- `CLAUDE.md`: reducido a `@AGENTS.md` más lo exclusivo de Claude Code.
- `docs/agentes/BITACORA.md` y `docs/agentes/ESTADO.md` (nuevos).
- `.gitignore`: se quita `.agents/skills/` para versionar las skills (D105). Revisadas: sin datos personales.
- `.agents/skills/analisis-integral/SKILL.md`: `D1–D96+` → `D1–D110+`.
**Verificación:** revisión de texto; sin código tocado.
**Desviaciones:** ninguna.
**Pendiente / siguiente paso:** Diego revisa, hace commit (sugerido: `docs(agentes): método de trabajo compartido` con `D105, D110 · B-0001`) y push.
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego al aprobar esta entrega
