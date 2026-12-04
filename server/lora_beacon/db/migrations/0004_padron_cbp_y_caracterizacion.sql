-- 0004_padron_cbp_y_caracterizacion: compañías oficiales CBP Peñaflor, padrón offline de voluntarios
-- y soporte de nodos sin caracterizar, detección de reinicios y conflictos telemetría vs. manual.
--
-- Convenciones de 0001_inicial.sql: sin BEGIN, COMMIT ni PRAGMA user_version.

CREATE TABLE companias (
    id           INTEGER PRIMARY KEY,
    nombre       TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    nombre_corto TEXT    NOT NULL CHECK (length(trim(nombre_corto)) > 0),
    color_hex    TEXT    NOT NULL CHECK (length(trim(color_hex)) > 0),
    rango_inicio INTEGER NOT NULL,
    rango_fin    INTEGER NOT NULL
) STRICT;

INSERT INTO companias (id, nombre, nombre_corto, color_hex, rango_inicio, rango_fin) VALUES
    (1, '1ª Compañía', '1ª Cía', '#1B3A6B', 110, 199),
    (2, '2ª Compañía', '2ª Cía', '#C81E1E', 210, 299),
    (3, '3ª Compañía', '3ª Cía', '#38BDF8', 310, 399),
    (4, '4ª Compañía', '4ª Cía', '#7A1C3A', 410, 499),
    (5, '5ª Compañía', '5ª Cía', '#1E5631', 510, 599),
    (6, '6ª Compañía', '6ª Cía', '#111827', 610, 699);

CREATE TABLE voluntarios (
    numero_servicio INTEGER PRIMARY KEY CHECK (numero_servicio > 0),
    nombre          TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    compania_id     INTEGER NOT NULL REFERENCES companias (id),
    rango           TEXT    NOT NULL DEFAULT 'Voluntario' CHECK (length(trim(rango)) > 0),
    especialidades  TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(especialidades)),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
) STRICT;
CREATE INDEX voluntarios_por_compania ON voluntarios (compania_id);

-- Evolución de bombero: permite nodos operativos sin caracterizar (caracterizado = 0)
-- y guarda los datos resueltos desde el padrón (sin datos médicos).
ALTER TABLE bombero ADD COLUMN caracterizado INTEGER NOT NULL DEFAULT 1 CHECK (caracterizado IN (0, 1));
ALTER TABLE bombero ADD COLUMN numero_servicio INTEGER;
ALTER TABLE bombero ADD COLUMN compania_id INTEGER REFERENCES companias (id);
ALTER TABLE bombero ADD COLUMN rango TEXT;
ALTER TABLE bombero ADD COLUMN especialidades TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(especialidades));
ALTER TABLE bombero ADD COLUMN origen_caracterizacion TEXT CHECK (origen_caracterizacion IN ('telemetria', 'manual'));

-- Notificaciones discretas de reinicio de wearable y conflicto telemetría vs. manual.
ALTER TABLE asignacion ADD COLUMN reinicio_sugerido_servicio INTEGER;
ALTER TABLE asignacion ADD COLUMN reinicio_sugerido_nombre TEXT;
ALTER TABLE asignacion ADD COLUMN conflicto_servicio INTEGER;
ALTER TABLE asignacion ADD COLUMN conflicto_nombre TEXT;
