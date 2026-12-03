-- 0003_clima_posiciones: clima manual (A15) y posiciones manuales del PM y de la infraestructura
-- (D46, D76, D86). Fase P7 del prototipo (docs/plan-prototipo-ci.md). Convenciones de 0001_inicial.sql.

-- Lecturas de clima en el puesto de mando (A15, SW-UI-11, D35).
-- fuente: 'manual' por defecto; queda tras un adaptador para conectar la estación portátil.
CREATE TABLE clima (
    id            INTEGER PRIMARY KEY,
    incidente_id  INTEGER REFERENCES incidente (id),
    temp_c        REAL,
    humedad_pct   REAL    CHECK (humedad_pct IS NULL OR (humedad_pct >= 0 AND humedad_pct <= 100)),
    viento_kmh    REAL    CHECK (viento_kmh IS NULL OR viento_kmh >= 0),
    viento_dir    TEXT,
    observacion   TEXT,
    fuente        TEXT    NOT NULL DEFAULT 'manual' CHECK (length(trim(fuente)) > 0),
    ts_lectura    TEXT    NOT NULL,
    ts_registro   TEXT    NOT NULL,
    perfil        TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf')),
    CHECK (
        temp_c IS NOT NULL
        OR humedad_pct IS NOT NULL
        OR viento_kmh IS NOT NULL
        OR length(trim(coalesce(viento_dir, ''))) > 0
        OR length(trim(coalesce(observacion, ''))) > 0
    )
) STRICT;
CREATE INDEX clima_por_incidente ON clima (incidente_id, id);

-- Posición del Puesto de Mando (D76, D86): por defecto sigue el GNSS del gateway; cuando un operador
-- la corrige ('manual'), manda sobre el GNSS hasta que se vuelva a 'gateway'.
CREATE TABLE pm_posicion (
    id            INTEGER PRIMARY KEY,
    incidente_id  INTEGER REFERENCES incidente (id),
    modo          TEXT    NOT NULL CHECK (modo IN ('manual', 'gateway')),
    lat           REAL    CHECK (lat BETWEEN -90 AND 90),
    lon           REAL    CHECK (lon BETWEEN -180 AND 180),
    alt_m         REAL,
    ts            TEXT    NOT NULL,
    perfil        TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf')),
    CHECK (
        (modo = 'gateway' AND lat IS NULL AND lon IS NULL)
        OR (modo = 'manual' AND lat IS NOT NULL AND lon IS NOT NULL)
    )
) STRICT;
CREATE INDEX pm_posicion_por_incidente ON pm_posicion (incidente_id, id);

-- Posición manual de repetidores / equipos de infraestructura (D46, A17).
CREATE TABLE infra_posicion (
    id              INTEGER PRIMARY KEY,
    dispositivo_id  TEXT    NOT NULL REFERENCES dispositivo (id),
    modo            TEXT    NOT NULL CHECK (modo IN ('manual', 'gnss')),
    lat             REAL    CHECK (lat BETWEEN -90 AND 90),
    lon             REAL    CHECK (lon BETWEEN -180 AND 180),
    alt_m           REAL,
    ts              TEXT    NOT NULL,
    perfil          TEXT    NOT NULL CHECK (perfil IN ('ci', 'ayudante_general', 'operador_rf')),
    CHECK (
        (modo = 'gnss' AND lat IS NULL AND lon IS NULL)
        OR (modo = 'manual' AND lat IS NOT NULL AND lon IS NOT NULL)
    )
) STRICT;
CREATE INDEX infra_posicion_por_dispositivo ON infra_posicion (dispositivo_id, id);
