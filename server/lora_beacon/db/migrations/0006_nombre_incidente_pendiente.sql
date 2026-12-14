-- migration: foreign-keys-off
CREATE TABLE incidente_nuevo (
    id           INTEGER PRIMARY KEY,
    nombre       TEXT    NOT NULL,
    tipo         TEXT    NOT NULL CHECK (tipo IN ('forestal', 'estructural', 'entrenamiento')),
    inicio       TEXT    NOT NULL,
    fin          TEXT,
    modo_sombra  INTEGER NOT NULL CHECK (modo_sombra IN (0, 1)),
    t_zona_min   INTEGER NOT NULL CHECK (t_zona_min > 0),
    t_rastro     TEXT    NOT NULL CHECK (length(trim(t_rastro)) > 0)
) STRICT;

INSERT INTO incidente_nuevo (id, nombre, tipo, inicio, fin, modo_sombra, t_zona_min, t_rastro)
SELECT id, nombre, tipo, inicio, fin, modo_sombra, t_zona_min, t_rastro
FROM incidente;

DROP TABLE incidente;
ALTER TABLE incidente_nuevo RENAME TO incidente;

CREATE UNIQUE INDEX incidente_un_solo_abierto ON incidente ((1)) WHERE fin IS NULL;

CREATE TRIGGER incidente_modo_sombra_fijo
BEFORE UPDATE OF modo_sombra ON incidente
WHEN NEW.modo_sombra IS NOT OLD.modo_sombra
BEGIN
    SELECT RAISE(ABORT, 'modo_sombra no cambia durante el incidente (A3)');
END;

