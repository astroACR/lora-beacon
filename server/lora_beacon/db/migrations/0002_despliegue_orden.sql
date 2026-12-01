-- 0002_despliegue_orden: despliegues de cuadrilla (D56, D58) y orden de la lista (D57).
-- Fase P3 del prototipo (docs/plan-prototipo-ci.md). Convenciones de 0001_inicial.sql.

-- Orden de las cuadrillas que fija el CI (D57, SW-UI-06). Una cuadrilla nueva queda al final de
-- su incidente (lo calcula el repositorio). Las cuadrillas que ya existían conservan el orden en
-- que se crearon.
ALTER TABLE cuadrilla ADD COLUMN orden INTEGER NOT NULL DEFAULT 0;
UPDATE cuadrilla SET orden = id;

-- Cada despliegue de una cuadrilla, desde "Desplegar" hasta "Replegar", con hora y perfil (D56).
-- Cada fila es un despliegue: el siguiente parte de cero y los anteriores quedan como registro
-- (D58). Los integrantes de cada despliegue salen de miembro_cuadrilla (quienes fueron miembros
-- en algún momento entre desde y hasta) y el tiempo total es hasta − desde.
-- A lo más un despliegue abierto por cuadrilla. Un despliegue cerrado no se modifica.
CREATE TABLE despliegue (
    id            INTEGER PRIMARY KEY,
    cuadrilla_id  INTEGER NOT NULL REFERENCES cuadrilla (id),
    desde         TEXT    NOT NULL,
    perfil_desde  TEXT    NOT NULL CHECK (perfil_desde IN ('ci', 'ayudante_general', 'operador_rf')),
    hasta         TEXT,
    perfil_hasta  TEXT    CHECK (perfil_hasta IN ('ci', 'ayudante_general', 'operador_rf')),
    CHECK ((hasta IS NULL) = (perfil_hasta IS NULL))
) STRICT;
CREATE UNIQUE INDEX despliegue_abierto_por_cuadrilla ON despliegue (cuadrilla_id) WHERE hasta IS NULL;
CREATE INDEX despliegue_por_cuadrilla ON despliegue (cuadrilla_id, id);

CREATE TRIGGER despliegue_cerrado_no_cambia
BEFORE UPDATE ON despliegue
WHEN OLD.hasta IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'un despliegue cerrado no se modifica (D58)');
END;
