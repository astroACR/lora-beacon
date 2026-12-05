-- 0005_pivote_nacional_y_coexistencia:
-- * D92 (Pivote nacional): desacople de CBP Peñaflor con tablas `cuerpo`, `oficialidad`,
--   `especialidades`, `companias.codigo`, `voluntarios.clave_radial` (y `compania_id` nullable),
--   y `bombero.clave_radial`. Instalaciones nuevas arrancan limpias (sin compañías de Peñaflor
--   cuando no hay voluntarios ni bomberos que las referencien).
-- * D93 (Coexistencia wearable individual, por cuadrilla/líder y sin wearable):
--   `asignacion.dispositivo_id` nullable para personal nominal sin equipo y `cuadrilla.sin_nominar`
--   para conteo rápido (+N) en terreno.
--
-- Convenciones de 0001_inicial.sql: sin BEGIN, COMMIT ni PRAGMA user_version.

CREATE TABLE cuerpo (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    nombre              TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    sigla               TEXT    NOT NULL CHECK (length(trim(sigla)) > 0),
    comuna              TEXT,
    region              TEXT,
    color_institucional TEXT,
    zona_utm            TEXT    NOT NULL DEFAULT 'auto' CHECK (zona_utm IN ('18S', '19S', 'auto'))
) STRICT;

CREATE TABLE oficialidad (
    id                  INTEGER PRIMARY KEY,
    cargo               TEXT    NOT NULL UNIQUE CHECK (length(trim(cargo)) > 0),
    ambito              TEXT    NOT NULL CHECK (ambito IN ('comandancia', 'compania')),
    tipo                TEXT    NOT NULL CHECK (tipo IN ('operativo', 'administrativo')),
    orden_mando         INTEGER NOT NULL DEFAULT 99,
    patron_clave_radial TEXT
) STRICT;

-- Plantilla base chilena de Oficialidad (100 % editable mediante el archivo .xlsx del Cuerpo).
INSERT INTO oficialidad (cargo, ambito, tipo, orden_mando, patron_clave_radial) VALUES
    ('1º Comandante',    'comandancia', 'operativo',      1,  'K1'),
    ('2º Comandante',    'comandancia', 'operativo',      2,  'K2'),
    ('3º Comandante',    'comandancia', 'operativo',      3,  'K3'),
    ('4º Comandante',    'comandancia', 'operativo',      4,  'K4'),
    ('Ayudante General', 'comandancia', 'operativo',      5,  'AG'),
    ('Inspector',        'comandancia', 'operativo',      6,  'INSP'),
    ('Capitán',          'compania',    'operativo',      10, '4{cia}'),
    ('Teniente 1º',      'compania',    'operativo',      11, '{cia}01'),
    ('Teniente 2º',      'compania',    'operativo',      12, '{cia}02'),
    ('Teniente 3º',      'compania',    'operativo',      13, '{cia}03'),
    ('Teniente 4º',      'compania',    'operativo',      14, '{cia}04'),
    ('Ayudante',         'compania',    'operativo',      15, '{cia}05'),
    ('Director',         'compania',    'administrativo', 90, NULL),
    ('Secretario',       'compania',    'administrativo', 91, NULL),
    ('Tesorero',         'compania',    'administrativo', 92, NULL),
    ('Intendente',       'compania',    'administrativo', 93, NULL),
    ('Maquinista',       'compania',    'administrativo', 95, NULL),
    ('Voluntario',       'compania',    'administrativo', 99, NULL);

CREATE TABLE especialidades (
    id                INTEGER PRIMARY KEY,
    nombre            TEXT    NOT NULL UNIQUE CHECK (length(trim(nombre)) > 0),
    abreviatura       TEXT    NOT NULL CHECK (length(trim(abreviatura)) > 0),
    mostrar_en_filtro INTEGER NOT NULL DEFAULT 1 CHECK (mostrar_en_filtro IN (0, 1))
) STRICT;

-- Evolución de companias: soporte de código de compañía/brigada (ej. '1'..'22', 'B1')
-- y rangos opcionales (0 = sin rango automático).
ALTER TABLE companias ADD COLUMN codigo TEXT;
UPDATE companias SET codigo = CAST(id AS TEXT) WHERE codigo IS NULL;

-- Si la instalación está limpia (sin voluntarios ni bomberos ligados a compañías), se retiran
-- las 6 compañías hard-coded de 0004 para arrancar con onboarding limpio (D92).
DELETE FROM companias
WHERE NOT EXISTS (SELECT 1 FROM voluntarios)
  AND NOT EXISTS (SELECT 1 FROM bombero WHERE compania_id IS NOT NULL);

-- Reconstrucción no destructiva de voluntarios: compania_id nullable (Comandancia) + clave_radial.
CREATE TABLE voluntarios_nueva (
    numero_servicio INTEGER PRIMARY KEY CHECK (numero_servicio > 0),
    nombre          TEXT    NOT NULL CHECK (length(trim(nombre)) > 0),
    compania_id     INTEGER REFERENCES companias (id),
    rango           TEXT    NOT NULL DEFAULT 'Voluntario' CHECK (length(trim(rango)) > 0),
    clave_radial    TEXT,
    especialidades  TEXT    NOT NULL DEFAULT '[]' CHECK (json_valid(especialidades)),
    activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
) STRICT;

INSERT INTO voluntarios_nueva (numero_servicio, nombre, compania_id, rango, clave_radial, especialidades, activo)
SELECT numero_servicio, nombre, compania_id, rango, NULL, especialidades, activo
FROM voluntarios;

DROP TABLE voluntarios;
ALTER TABLE voluntarios_nueva RENAME TO voluntarios;
CREATE INDEX voluntarios_por_compania ON voluntarios (compania_id);

-- Evolución de bombero: clave_radial explícita o resuelta desde Oficialidad/Padrón.
ALTER TABLE bombero ADD COLUMN clave_radial TEXT;

-- Reconstrucción no destructiva de asignacion (D93): dispositivo_id nullable para personal sin wearable.
CREATE TABLE asignacion_nueva (
    id                         INTEGER PRIMARY KEY,
    incidente_id               INTEGER NOT NULL REFERENCES incidente (id),
    bombero_id                 INTEGER NOT NULL REFERENCES bombero (id),
    dispositivo_id             TEXT    REFERENCES dispositivo (id),
    desde                      TEXT    NOT NULL,
    hasta                      TEXT,
    reinicio_sugerido_servicio INTEGER,
    reinicio_sugerido_nombre   TEXT,
    conflicto_servicio         INTEGER,
    conflicto_nombre           TEXT
) STRICT;

INSERT INTO asignacion_nueva (
    id, incidente_id, bombero_id, dispositivo_id, desde, hasta,
    reinicio_sugerido_servicio, reinicio_sugerido_nombre, conflicto_servicio, conflicto_nombre
)
SELECT
    id, incidente_id, bombero_id, dispositivo_id, desde, hasta,
    reinicio_sugerido_servicio, reinicio_sugerido_nombre, conflicto_servicio, conflicto_nombre
FROM asignacion;

DROP TABLE asignacion;
ALTER TABLE asignacion_nueva RENAME TO asignacion;

CREATE UNIQUE INDEX asignacion_abierta_por_dispositivo
    ON asignacion (incidente_id, dispositivo_id) WHERE hasta IS NULL AND dispositivo_id IS NOT NULL;
CREATE UNIQUE INDEX asignacion_abierta_por_bombero
    ON asignacion (incidente_id, bombero_id) WHERE hasta IS NULL;
CREATE INDEX asignacion_por_bombero ON asignacion (bombero_id);

-- Evolución de cuadrilla (D93): conteo rápido de integrantes sin nominar (+N).
ALTER TABLE cuadrilla ADD COLUMN sin_nominar INTEGER NOT NULL DEFAULT 0 CHECK (sin_nominar >= 0);
